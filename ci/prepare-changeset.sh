#!/usr/bin/env bash
# Prepare and review a CloudFormation change set. This script NEVER executes it.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# Preparation requires the deployment role, but is not a Bitbucket deployment
# environment step. The repository variable is deliberately named separately.
if [[ -n "${AWS_DEPLOY_ROLE_ARN:-}" ]]; then
  export AWS_OIDC_ROLE_ARN="$AWS_DEPLOY_ROLE_ARN"
fi
source "$SCRIPT_DIR/assume-role.sh"

: "${STACK_NAME:?STACK_NAME is not set}"
: "${AWS_DEFAULT_REGION:?AWS_DEFAULT_REGION is not set}"
: "${BITBUCKET_COMMIT:?BITBUCKET_COMMIT is required; local fallback is intentionally disabled}"
: "${BITBUCKET_BUILD_NUMBER:?BITBUCKET_BUILD_NUMBER is required}"

TEMPLATE_FILE="${TEMPLATE:-template.yaml}"
ARTIFACT_DIR="changeset"
META_FILE="$ARTIFACT_DIR/meta.json"
REVIEW_FILE="$ARTIFACT_DIR/review.txt"
mkdir -p "$ARTIFACT_DIR"

if [[ ! -f "$TEMPLATE_FILE" ]]; then
  echo "ERROR: CloudFormation template not found: $TEMPLATE_FILE" >&2
  exit 1
fi
if ! [[ "$BITBUCKET_COMMIT" =~ ^[0-9a-fA-F]{40}([0-9a-fA-F]{24})?$ ]]; then
  echo "ERROR: BITBUCKET_COMMIT is not a 40- or 64-character commit ID." >&2
  exit 1
fi
if ! [[ "$BITBUCKET_BUILD_NUMBER" =~ ^[0-9]+$ ]]; then
  echo "ERROR: BITBUCKET_BUILD_NUMBER must be numeric." >&2
  exit 1
fi

ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
COMMIT_SHA="$BITBUCKET_COMMIT"
CS_NAME="bb-${BITBUCKET_BUILD_NUMBER}-${STACK_NAME:0:80}"
CAPABILITIES="${CAPABILITIES:-CAPABILITY_NAMED_IAM}"

# Resolve CREATE versus UPDATE. Only the explicit missing-stack response
# permits CREATE; authorization, networking, throttling and other errors abort.
if DESCRIBE_JSON="$(aws cloudformation describe-stacks \
    --region "$AWS_DEFAULT_REGION" --stack-name "$STACK_NAME" --output json 2>&1)"; then
  STACK_STATUS="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["Stacks"][0]["StackStatus"])' <<< "$DESCRIBE_JSON")"
  case "$STACK_STATUS" in
    CREATE_COMPLETE|UPDATE_COMPLETE|UPDATE_ROLLBACK_COMPLETE|IMPORT_COMPLETE)
      CHANGE_SET_TYPE="UPDATE"
      ;;
    *)
      echo "ERROR: Stack is in non-deployable state '$STACK_STATUS'; recover it before preparing a change set." >&2
      exit 1
      ;;
  esac
else
  if grep -Fq "Stack with id $STACK_NAME does not exist" <<< "$DESCRIBE_JSON" ||
     grep -Fq "Stack with id '$STACK_NAME' does not exist" <<< "$DESCRIBE_JSON"; then
    CHANGE_SET_TYPE="CREATE"
  else
    echo "ERROR: Could not determine stack state; refusing to assume CREATE." >&2
    echo "$DESCRIBE_JSON" >&2
    exit 1
  fi
fi

# Remove only a stale change set with this deterministic name. Unexpected
# describe errors are not treated as absence.
if EXISTING_CS="$(aws cloudformation describe-change-set \
    --region "$AWS_DEFAULT_REGION" --stack-name "$STACK_NAME" \
    --change-set-name "$CS_NAME" --output json 2>&1)"; then
  aws cloudformation delete-change-set --region "$AWS_DEFAULT_REGION" \
    --stack-name "$STACK_NAME" --change-set-name "$CS_NAME"
else
  if ! grep -Eqi "ChangeSet .* does not exist|change set .* does not exist|does not exist" <<< "$EXISTING_CS"; then
    echo "ERROR: Could not safely inspect the prior change set '$CS_NAME'." >&2
    echo "$EXISTING_CS" >&2
    exit 1
  fi
fi

echo "Preparing $CHANGE_SET_TYPE change set for $STACK_NAME"
echo "AWS account: $ACCOUNT_ID | Region: $AWS_DEFAULT_REGION | Commit: $COMMIT_SHA"

set +e
CREATE_OUT="$(aws cloudformation create-change-set \
  --region "$AWS_DEFAULT_REGION" \
  --stack-name "$STACK_NAME" \
  --change-set-name "$CS_NAME" \
  --change-set-type "$CHANGE_SET_TYPE" \
  --template-body "file://$TEMPLATE_FILE" \
  --capabilities "$CAPABILITIES" \
  --query Id --output text 2>&1)"
CREATE_RC=$?
set -e

if [[ $CREATE_RC -ne 0 ]]; then
  if grep -Eqi "didn't contain changes|No updates are to be performed" <<< "$CREATE_OUT"; then
    echo "No infrastructure changes detected."
    python3 - "$META_FILE" "$STACK_NAME" "$AWS_DEFAULT_REGION" "$ACCOUNT_ID" "$COMMIT_SHA" "$CS_NAME" "$CHANGE_SET_TYPE" <<'PY'
import json, sys, datetime
path, stack, region, account, commit, name, change_type = sys.argv[1:]
meta = {
    "schema_version": 1, "no_changes": True, "stack_name": stack,
    "region": region, "account_id": account, "commit_sha": commit,
    "change_set_name": name, "change_set_type": change_type,
    "change_set_arn": "", "review_sha256": "",
    "prepared_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
}
with open(path, "w", encoding="utf-8") as f:
    json.dump(meta, f, sort_keys=True, indent=2)
    f.write("\n")
PY
    printf 'NO CHANGES for %s at commit %s\n' "$STACK_NAME" "$COMMIT_SHA" > "$REVIEW_FILE"
    exit 0
  fi
  echo "ERROR: create-change-set failed: $CREATE_OUT" >&2
  exit 1
fi

CS_ARN="$CREATE_OUT"
if [[ -z "$CS_ARN" || "$CS_ARN" == "None" ]]; then
  echo "ERROR: AWS returned no change-set ARN." >&2
  exit 1
fi

# Waiter failure is expected for FAILED/no-op change sets; inspect authoritative
# status immediately afterward and accept only the documented no-change reason.
set +e
aws cloudformation wait change-set-create-complete --region "$AWS_DEFAULT_REGION" \
  --stack-name "$STACK_NAME" --change-set-name "$CS_ARN"
WAITER_RC=$?
set -e

CS_JSON="$(aws cloudformation describe-change-set --region "$AWS_DEFAULT_REGION" \
  --stack-name "$STACK_NAME" --change-set-name "$CS_ARN" --output json)"
CS_STATUS="$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("Status",""))' <<< "$CS_JSON")"
CS_REASON="$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("StatusReason",""))' <<< "$CS_JSON")"

if [[ "$CS_STATUS" == "FAILED" ]] && grep -Eqi "didn't contain changes|No updates are to be performed" <<< "$CS_REASON"; then
  aws cloudformation delete-change-set --region "$AWS_DEFAULT_REGION" \
    --stack-name "$STACK_NAME" --change-set-name "$CS_ARN" || true
  python3 - "$META_FILE" "$STACK_NAME" "$AWS_DEFAULT_REGION" "$ACCOUNT_ID" "$COMMIT_SHA" "$CS_NAME" "$CHANGE_SET_TYPE" <<'PY'
import json, sys, datetime
path, stack, region, account, commit, name, change_type = sys.argv[1:]
meta = {
    "schema_version": 1, "no_changes": True, "stack_name": stack,
    "region": region, "account_id": account, "commit_sha": commit,
    "change_set_name": name, "change_set_type": change_type,
    "change_set_arn": "", "review_sha256": "",
    "prepared_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
}
with open(path, "w", encoding="utf-8") as f:
    json.dump(meta, f, sort_keys=True, indent=2)
    f.write("\n")
PY
  printf 'NO CHANGES for %s at commit %s\n' "$STACK_NAME" "$COMMIT_SHA" > "$REVIEW_FILE"
  echo "No infrastructure changes; nothing is available for approval."
  exit 0
fi

if [[ "$CS_STATUS" != "CREATE_COMPLETE" ]]; then
  echo "ERROR: Change set status '$CS_STATUS' (waiter rc=$WAITER_RC); expected CREATE_COMPLETE. $CS_REASON" >&2
  exit 1
fi

# Hash a stable review projection, excluding volatile status/timestamp fields.
REVIEW_SHA="$(python3 -c '
import hashlib, json, sys
d=json.load(sys.stdin)
keys=("StackId","ChangeSetId","ChangeSetName","ChangeSetType","Parameters",
      "Capabilities","Changes","RollbackConfiguration","NotificationARNs",
      "Tags","RoleARN","IncludeNestedStacks","OnStackFailure","DeploymentMode")
projection={k:d[k] for k in keys if k in d}
raw=json.dumps(projection, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()
print(hashlib.sha256(raw).hexdigest())
' <<< "$CS_JSON")"

printf '%s' "$CS_JSON" > "$ARTIFACT_DIR/change-set.json"
python3 - "$ARTIFACT_DIR/change-set.json" "$REVIEW_FILE" "$COMMIT_SHA" "$REVIEW_SHA" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as source:
    data=json.load(source)
path, commit, digest=sys.argv[2:]
lines=[
  "ASISBUSINESS CLOUDFORMATION CHANGE-SET REVIEW",
  f"Stack: {data.get('StackName','')}",
  f"Change set ARN: {data.get('ChangeSetId','')}",
  f"Change set type: {data.get('ChangeSetType','')}",
  f"Commit SHA: {commit}",
  f"Review projection SHA-256: {digest}",
  f"Capabilities: {', '.join(data.get('Capabilities',[]))}",
  "",
  "RESOURCE CHANGES:"
]
for item in data.get("Changes",[]):
    rc=item.get("ResourceChange",{})
    lines.append(
      f"- {rc.get('Action')} | {rc.get('LogicalResourceId')} | "
      f"{rc.get('ResourceType')} | Replacement={rc.get('Replacement')} | "
      f"Scope={','.join(rc.get('Scope',[]))}"
    )
    if rc.get("PolicyAction"):
        lines.append(f"  PolicyAction: {rc['PolicyAction']}")
    if rc.get("Details"):
        for detail in rc["Details"]:
            target=detail.get("Target",{})
            lines.append(
              f"  Detail: {target.get('Attribute')} {target.get('Name')} "
              f"{target.get('RequiresRecreation')}"
            )
lines.append("")
lines.append("Review every Remove, replacement, IAM resource, and policy change before approval.")
with open(path,"w",encoding="utf-8") as f:
    f.write("\n".join(lines)+"\n")
print("\n".join(lines))
PY

python3 - "$META_FILE" "$STACK_NAME" "$AWS_DEFAULT_REGION" "$ACCOUNT_ID" "$COMMIT_SHA" "$CS_NAME" "$CHANGE_SET_TYPE" "$CS_ARN" "$REVIEW_SHA" <<'PY'
import json, sys, datetime
path, stack, region, account, commit, name, change_type, arn, digest=sys.argv[1:]
meta = {
    "schema_version": 1, "no_changes": False, "stack_name": stack,
    "region": region, "account_id": account, "commit_sha": commit,
    "change_set_name": name, "change_set_type": change_type,
    "change_set_arn": arn, "review_sha256": digest,
    "prepared_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
}
with open(path, "w", encoding="utf-8") as f:
    json.dump(meta, f, sort_keys=True, indent=2)
    f.write("\n")
PY

echo "Review artifacts written to $ARTIFACT_DIR/. Nothing has been executed."

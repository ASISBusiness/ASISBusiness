#!/usr/bin/env bash
# Execute only the exact reviewed change set after binding and availability checks.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"
source "$SCRIPT_DIR/assume-role.sh"

: "${STACK_NAME:?STACK_NAME is not set}"
: "${AWS_DEFAULT_REGION:?AWS_DEFAULT_REGION is not set}"
: "${BITBUCKET_COMMIT:?BITBUCKET_COMMIT is required; local fallback is intentionally disabled}"

META_FILE="changeset/meta.json"
[[ -f "$META_FILE" ]] || { echo "ERROR: Missing $META_FILE artifact." >&2; exit 1; }

ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
COMMIT_SHA="$BITBUCKET_COMMIT"

# Parse JSON strictly as data. Validate all deployment bindings before honoring
# the no-change marker or using the ARN. No artifact content is sourced/evaluated.
PARSED="$(python3 - "$META_FILE" "$STACK_NAME" "$AWS_DEFAULT_REGION" "$ACCOUNT_ID" "$COMMIT_SHA" <<'PY'
import json, re, sys
path, stack, region, account, commit=sys.argv[1:]
try:
    with open(path, encoding="utf-8") as f:
        m=json.load(f)
except Exception as e:
    sys.exit(f"Invalid metadata JSON: {e}")
required=("schema_version","no_changes","stack_name","region","account_id","commit_sha",
          "change_set_name","change_set_type","change_set_arn","review_sha256")
missing=[k for k in required if k not in m]
if missing:
    sys.exit("Metadata missing keys: "+", ".join(missing))
if m["schema_version"] != 1:
    sys.exit("Unsupported metadata schema version")
for key, expected in (("stack_name",stack),("region",region),
                      ("account_id",account),("commit_sha",commit)):
    if m.get(key) != expected:
        sys.exit(f"{key} mismatch: prepared={m.get(key)!r}, current={expected!r}")
if not re.fullmatch(r"[0-9a-fA-F]{40}([0-9a-fA-F]{24})?", m["commit_sha"]):
    sys.exit("Invalid commit SHA in metadata")
if m["no_changes"] is True:
    if m["change_set_arn"] or m["review_sha256"]:
        sys.exit("No-change metadata must not contain an ARN or review digest")
    print("NO_CHANGES")
    raise SystemExit(0)
if m["no_changes"] is not False:
    sys.exit("no_changes must be a JSON boolean")
if m["change_set_type"] not in ("CREATE","UPDATE"):
    sys.exit("Invalid change_set_type")
if not re.fullmatch(
    r"arn:[a-z0-9-]+:cloudformation:[a-z0-9-]+:\d{12}:changeSet/[^/]+/[A-Za-z0-9-]+",
    m["change_set_arn"]
):
    sys.exit("Invalid change_set_arn")
if not re.fullmatch(r"[0-9a-f]{64}", m["review_sha256"]):
    sys.exit("Invalid review_sha256")
print(m["change_set_arn"])
PY
)"

if [[ "$PARSED" == "NO_CHANGES" ]]; then
  echo "Verified no-change record for commit $COMMIT_SHA. Nothing to execute."
  exit 0
fi
CS_ARN="$PARSED"

CS_CHECK_FILE="changeset/current-change-set.json"
aws cloudformation describe-change-set --region "$AWS_DEFAULT_REGION" \
  --stack-name "$STACK_NAME" --change-set-name "$CS_ARN" --output json > "$CS_CHECK_FILE"

# Validate exact stack ARN ownership and compare the stable review projection.
python3 - "$CS_CHECK_FILE" "$STACK_NAME" "$AWS_DEFAULT_REGION" "$ACCOUNT_ID" "$CS_ARN" "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["review_sha256"])' "$META_FILE")" <<'PY'
import hashlib, json, re, sys
raw_path, expected_stack, region, account, arn, expected_digest=sys.argv[1:]
with open(raw_path, encoding="utf-8") as source:
    d=json.load(source)
if d.get("Status") != "CREATE_COMPLETE":
    sys.exit(f"Change set Status is {d.get('Status')!r}, expected CREATE_COMPLETE")
if d.get("ExecutionStatus") != "AVAILABLE":
    sys.exit(f"Change set ExecutionStatus is {d.get('ExecutionStatus')!r}, expected AVAILABLE")
if d.get("ChangeSetId") != arn:
    sys.exit("AWS returned a different ChangeSetId")
stack_id=d.get("StackId","")
m=re.fullmatch(r"arn:([^:]+):cloudformation:([^:]+):(\d{12}):stack/([^/]+)/([^/]+)",stack_id)
if not m:
    sys.exit(f"Unrecognized StackId: {stack_id!r}")
partition, stack_region, stack_account, stack_name, _=m.groups()
if (stack_region,stack_account,stack_name)!=(region,account,expected_stack):
    sys.exit("StackId partition/account/region/name does not match deployment context")
keys=("StackId","ChangeSetId","ChangeSetName","ChangeSetType","Parameters",
      "Capabilities","Changes","RollbackConfiguration","NotificationARNs",
      "Tags","RoleARN","IncludeNestedStacks","OnStackFailure","DeploymentMode")
projection={k:d[k] for k in keys if k in d}
raw_projection=json.dumps(projection,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
actual=hashlib.sha256(raw_projection).hexdigest()
if actual != expected_digest:
    sys.exit(f"Review digest mismatch: prepared={expected_digest}, current={actual}")
print(f"Verified StackId: {stack_id}")
print(f"Verified review SHA-256: {actual}")
PY
rm -f "$CS_CHECK_FILE"

# Best-effort concurrent change-set guard. This narrows, but cannot eliminate,
# the race between this check and ExecuteChangeSet without an external lock.
LIVE_OTHERS="$(aws cloudformation list-change-sets --region "$AWS_DEFAULT_REGION" \
  --stack-name "$STACK_NAME" --output json | python3 -c '
import json,sys
d=json.load(sys.stdin)
for s in d.get("Summaries",[]):
    if s.get("ChangeSetId") and s.get("Status")=="CREATE_COMPLETE" and \
       s.get("ExecutionStatus")=="AVAILABLE":
        print(s["ChangeSetId"])
')"
while IFS= read -r other; do
  [[ -z "$other" || "$other" == "$CS_ARN" ]] && continue
  echo "ERROR: Another available change set exists for this stack: $other" >&2
  echo "Refusing execution; resolve the competing review first." >&2
  exit 1
done <<< "$LIVE_OTHERS"

echo "Executing reviewed change set: $CS_ARN"
aws cloudformation execute-change-set --region "$AWS_DEFAULT_REGION" \
  --stack-name "$STACK_NAME" --change-set-name "$CS_ARN"

if [[ "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["change_set_type"])' "$META_FILE")" == "CREATE" ]]; then
  aws cloudformation wait stack-create-complete --region "$AWS_DEFAULT_REGION" --stack-name "$STACK_NAME"
else
  aws cloudformation wait stack-update-complete --region "$AWS_DEFAULT_REGION" --stack-name "$STACK_NAME"
fi

FINAL_JSON="$(aws cloudformation describe-stacks --region "$AWS_DEFAULT_REGION" \
  --stack-name "$STACK_NAME" --output json)"
FINAL_STATUS="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["Stacks"][0]["StackStatus"])' <<< "$FINAL_JSON")"
case "$FINAL_STATUS" in
  CREATE_COMPLETE|UPDATE_COMPLETE) ;;
  *) echo "ERROR: Stack did not reach a successful terminal state: $FINAL_STATUS" >&2; exit 1 ;;
esac

echo "SUCCESS: $STACK_NAME reached $FINAL_STATUS"
echo "Stack outputs (keys only; values are intentionally not printed):"
python3 -c '
import json,sys
for item in json.load(sys.stdin)["Stacks"][0].get("Outputs",[]):
    print(" - "+item.get("OutputKey","<unnamed>"))
' <<< "$FINAL_JSON"

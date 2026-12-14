# ASISBUSINESS CloudFormation deployment gate

## Scope and current state

This branch adds a two-phase CloudFormation deployment gate for Bitbucket
Pipelines. It does not deploy infrastructure, change AWS, create IAM roles,
or configure Bitbucket variables.

The source branch did not contain:
- \`template.yaml\`
- \`bitbucket-oidc-role.yaml\`
- an existing \`bitbucket-pipelines.yml\`
- \`ci/assume-role.sh\`

The OIDC helper and pipeline configuration are therefore new. The IAM file
is a policy patch only. A production deployment cannot proceed until the
application template and actual role policy/trust configuration are supplied
and independently reviewed.

## Branch behavior

- \`oidc-migration\`: validation and static checks only. There is no change-set
  preparation or Production deployment step on this branch.
- \`main\`: validation, then change-set preparation, then one manual
  \`Production\` deployment step that executes the exact reviewed ARN.
- \`default\`: static checks only.

The Production step is manual. There is no automatic CloudFormation execution.

## Bitbucket variables

Repository variables:
- \`AWS_OIDC_ROLE_ARN\`: ValidateRole ARN for validation steps.
- \`AWS_DEPLOY_ROLE_ARN\`: DeployRole ARN for the prepare step.
- \`AWS_DEFAULT_REGION\`: target AWS region.
- \`STACK_NAME\`: intended CloudFormation stack name.

Deployment variable under Deployments > Production:
- \`AWS_OIDC_ROLE_ARN\`: DeployRole ARN.

The prepare script maps \`AWS_DEPLOY_ROLE_ARN\` to \`AWS_OIDC_ROLE_ARN\`
within its own process before sourcing the OIDC helper. The execution step
receives the deployment-scoped \`AWS_OIDC_ROLE_ARN\`.

## Required prerequisites

1. Add and review the real \`template.yaml\`. It is intentionally not invented.
2. Integrate \`bitbucket-oidc-policy-patch.yaml\` into the actual DeployRole
   policy and verify the role's OIDC trust conditions against the Bitbucket
   workspace, repository, and deployment environment.
3. Configure the variables above in Bitbucket. No variables were changed here.
4. Confirm the Bitbucket OIDC token audience and subject claims match the AWS
   trust policy.
5. Ensure the AWS CLI image provides \`python3\`; the scripts use Python for
   strict JSON parsing and canonical review hashing.
6. Review the exact IAM permissions required by the application template,
   including any \`iam:PassRole\` requirement if a CloudFormation service role
   is supplied.

## Gate controls

Preparation:
- Requires Bitbucket's exact \`BITBUCKET_COMMIT\`; no local HEAD fallback.
- Determines CREATE versus UPDATE only from an explicit missing-stack error.
  Other AWS errors fail closed.
- Allows only known stable stack states for UPDATE.
- Creates a deterministic change-set name and never executes it.
- Publishes \`changeset/meta.json\` and \`changeset/review.txt\`.
- Binds metadata to stack, account, region, commit, change-set ARN, and a
  SHA-256 digest of a stable change-set review projection.

Execution:
- Parses JSON as data; it never sources or evaluates artifact contents.
- Rechecks stack, account, region, and commit before honoring a no-change
  marker or executing.
- Re-fetches the exact change set and requires Status=CREATE_COMPLETE and
  ExecutionStatus=AVAILABLE.
- Verifies the returned StackId's account, region, and stack name.
- Recomputes the review digest and refuses a mismatch.
- Rejects another available change set on the same stack.
- Executes the exact reviewed ARN and checks the final terminal stack state.
- Prints output keys only, not values, to reduce accidental disclosure.

## Concurrency and artifact limitations

The ListChangeSets check is best-effort and does not provide mutual exclusion.
Two pipelines can pass the check concurrently. Production-grade serialization
requires a separately provisioned distributed lock (for example, DynamoDB
conditional writes with lease ownership and expiry) and corresponding
least-privilege IAM permissions. That infrastructure is deliberately not
created or modified by this change.

The SHA-256 digest detects a changed review projection when the execution step
re-fetches the AWS change set. It is not a digital signature and does not
protect against an actor able to replace both the Bitbucket artifact and its
metadata. For stronger approval evidence, store signed review manifests in a
separately controlled evidence system.

## Validation and smoke-test plan

Before production:
1. Run shell syntax checks and YAML parsing.
2. Run Python compile/JSON parsing tests.
3. Run IAM policy validation against the completed role template.
4. Verify ValidateRole and DeployRole caller identities independently.
5. Test CREATE, UPDATE, no-change, invalid metadata, wrong account, wrong
   region, wrong commit, review digest mismatch, unavailable change set, and
   concurrent change-set rejection against a disposable stack.
6. Confirm the manual Production deployment step is the only execution path.
7. Preserve pipeline logs, review artifact, commit SHA, change-set ARN,
   caller identity, and final stack status.

No AWS calls, role changes, Bitbucket variable changes, deployments, or
production approvals were performed while preparing this branch.

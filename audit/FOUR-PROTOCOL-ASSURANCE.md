# Four-Protocol Assurance Framework

## Purpose and boundary

This framework defines a required evidence register for governance, technical integrity, execution state, and independent close-out. It is an ASISBUSINESS evidence-control layer for engineering and deployment reviews.

It does **not** execute deployments, access cloud accounts, sign transactions, broadcast blockchain transactions, inspect live chain state, or certify third-party protocols. A repository record is not proof of an external event. Balancer-specific findings must be closed against Balancer-controlled source material and independently retrieved network evidence, not by this repository.

## Evidence vocabulary

Use these statuses exactly:

- \`NOT_STARTED\`: no work or evidence recorded.
- \`IN_PROGRESS\`: work is underway; acceptance criteria remain open.
- \`EVIDENCE_INCOMPLETE\`: some evidence exists, but it is insufficient.
- \`BLOCKED\`: an external dependency or unresolved critical finding prevents completion.
- \`VERIFIED\`: the required controls are recorded as reviewed for their stated scope. The validator checks the manifest declaration and consistency only; it does not authenticate evidence or prove reviewer independence.

Never convert a missing value, unavailable source, skipped test, unsupported network, or unverified assertion into a successful result.

## Mandatory control register

Every manifest must contain every control below, exactly once, with the registered identifier and description. Additional controls require a reviewed manifest-version change rather than silently changing the scope.

### Protocol 1: Governance and authorization

| Control ID | Required control |
|---|---|
| GOV-001 | Privileged role and permission inventory |
| GOV-002 | Temporary grant, revocation, and retained-role disposition |
| GOV-003 | Authorization exceptions, owner, and independent review |

Acceptance requires a complete role inventory and explicit disposition for every privileged permission. Unknown or unobserved roles remain open.

### Protocol 2: Payload and technical integrity

| Control ID | Required control |
|---|---|
| TECH-001 | Exact source commit and immutable payload digest |
| TECH-002 | Network, contract, selector, parameter, ordering, and dependency validation |
| TECH-003 | Reproducible static checks and simulation disposition |

Acceptance requires reproducible validation of the exact reviewed payload. A successful simulation is not proof of execution or final state. Unsupported simulations must remain blocked or incomplete.

### Protocol 3: Execution and observed state

| Control ID | Required control |
|---|---|
| EXEC-001 | Authorized execution reference, receipt, block identity, and finality |
| EXEC-002 | Independent post-execution state reads |
| EXEC-003 | Expected-versus-observed reconciliation and exception disposition |

Acceptance requires independent evidence for each required execution and post-state assertion. A merged pull request, generated transaction file, successful simulation, or unconfirmed transaction is not execution proof.

### Protocol 4: Independent close-out and resilience

| Control ID | Required control |
|---|---|
| CLOSE-001 | In-scope resource inventory and exception reconciliation |
| CLOSE-002 | Recovery, withdrawal, rollback, and continuity-path review |
| CLOSE-003 | Monitoring ownership, escalation path, and review cadence |
| CLOSE-004 | Distribution and claims logic review before activation |

Acceptance requires no unresolved critical findings, documented owners for residual risks, and an approved close-out record.

## Evidence record schema

Every evidence item must include:

- A unique \`evidence_id\`.
- A human-readable description and explicit scope.
- A stable \`source_ref\` identifying the source artifact or system record.
- An \`artifact_type\`: \`file\`, \`system_record\`, or \`controlled_reference\`.
- An observation timestamp in UTC.
- A SHA-256 digest for file-based evidence. For non-file evidence, a digest is optional.
- Reviewer identity and review timestamp for evidence attached to a control marked \`VERIFIED\`.

Timestamps must be real UTC calendar timestamps, not future-dated, and the review timestamp must not precede observation. Reviewer identity is a declaration: the validator cannot establish that the reviewer is independent, that a source reference exists, or that a digest matches the referenced artifact.

Do not place credentials, private keys, access tokens, personal data, or secret environment values in this repository. Store restricted evidence in an approved evidence system and reference its controlled identifier.

## Status consistency

- A protocol status must equal the aggregate of its control statuses.
- The overall status must equal the aggregate protocol status, except that an open critical finding makes the overall status \`BLOCKED\`.
- \`VERIFIED\` is permitted only when all required controls and protocols are \`VERIFIED\` and no critical finding remains open.
- Missing required controls, duplicate identifiers, unknown fields, malformed timestamps, and inconsistent statuses are rejected.

## Gate modes and interpretation

The validator provides two distinct modes:

1. **Structural mode** (default): validates schema, mandatory controls, evidence metadata, and status consistency. An intentionally incomplete but structurally correct register can exit zero. This is not acceptance.
2. **Strict acceptance mode** (\`--require-verified\`): exits non-zero unless the manifest declares every required control verified, the overall status is verified, and no critical finding is open. Use this mode for any future CI acceptance gate.

The strict result means only that the manifest's declared acceptance conditions are complete. It does **not** authenticate external evidence, confirm reviewer independence, or prove the truth or sufficiency of any assertion. Never describe a successful validator run as independent evidence verification.

For machine-readable output, add \`--json\`. The output explicitly sets \`evidence_authenticated\` to \`false\`.

## Local validation

Structural review:

\`\`\`sh
python3 audit/validate_evidence.py audit/evidence-manifest.example.json
\`\`\`

Strict acceptance check:

\`\`\`sh
python3 audit/validate_evidence.py --require-verified audit/evidence-manifest.example.json
\`\`\`

Unit tests:

\`\`\`sh
python3 -m unittest audit.test_validate_evidence -v
\`\`\`

The example manifest intentionally remains incomplete. Structural mode should accept its structure; strict mode must reject it. No cloud, blockchain, or deployment API is called by these commands.

## Operational safety

- No deployment is triggered by this framework.
- No AWS account, IAM role, Bitbucket variable, or cloud resource is modified.
- No blockchain wallet, Safe, signer, RPC, or transaction endpoint is invoked.
- No automatic approval, merge, or production release is granted.

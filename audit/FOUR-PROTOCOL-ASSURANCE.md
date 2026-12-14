# Four-Protocol Assurance Framework

## Purpose and boundary

This framework provides a fail-closed evidence register for governance, technical integrity, execution state, and independent close-out. It is an evidence-control layer for ASISBUSINESS engineering and deployment reviews.

It does **not** execute deployments, access cloud accounts, sign transactions, broadcast blockchain transactions, inspect live chain state, or certify third-party protocols. A repository record is not proof of an external event. Balancer-specific findings must be closed against Balancer-controlled source material and independently retrieved network evidence, not by this repository.

## Evidence vocabulary

Use these statuses exactly:

- `NOT_STARTED`: no work or evidence recorded.
- `IN_PROGRESS`: work is underway; acceptance criteria remain open.
- `EVIDENCE_INCOMPLETE`: some evidence exists, but it is insufficient.
- `BLOCKED`: an external dependency or control prevents completion.
- `VERIFIED`: an identified reviewer has reviewed the referenced evidence for the stated scope. This label records a review decision; the validator only checks manifest completeness and does not independently verify the evidence.

Never convert a missing value, unavailable source, skipped test, unsupported network, or unverified assertion into a successful result.

## Protocol 1: Governance and authorization

Required controls:

- Record the system, environment, owner, approver, and review period.
- Inventory privileged roles and permissions.
- Identify temporary grants, intended revocations, retained administrative roles, and documented exceptions.
- Attach source references for authorization policy and observed role state.
- Record independent reviewer and review timestamp.

Acceptance requires a complete role inventory and explicit disposition for every privileged permission. Unknown or unobserved roles remain open.

## Protocol 2: Payload and technical integrity

Required controls:

- Identify the exact source commit and immutable payload digest.
- Validate target environment, network/chain identifiers, contract addresses, function selectors, parameter values, ordering, and dependencies.
- Record static checks and simulation results separately.
- Treat unsupported simulations as `BLOCKED` or `EVIDENCE_INCOMPLETE`, never as success.
- Record the tool, version, input digest, output reference, and reviewer.

Acceptance requires reproducible validation of the exact reviewed payload. A successful simulation is not proof of execution or final state.

## Protocol 3: Execution and observed state

Required controls:

- Record the authorized execution reference and transaction identifier, where applicable.
- Record receipt/status, network, block number, block hash, timestamp, and finality evidence.
- Read back relevant post-execution state independently.
- Record expected versus observed values and any deviations.
- Keep planned, submitted, observed, and independently verified states distinct.

Acceptance requires independent evidence for each required execution and post-state assertion. A merged pull request, generated transaction file, successful simulation, or unconfirmed transaction is not execution proof.

## Protocol 4: Independent close-out and resilience

Required controls:

- Reconcile all in-scope resources and exceptions.
- Verify recovery, rollback, withdrawal, and operational-continuity paths where applicable.
- Assign monitoring ownership, escalation paths, and review cadence.
- Record future milestones separately from currently due controls.
- Require independent review of any distribution, claims, or irreversible settlement logic before activation.

Acceptance requires no unresolved critical findings, documented owners for residual risks, and an approved close-out record.

## Evidence record minimum

Every evidence item must include:

- A stable control identifier.
- A human-readable description and scope.
- A reference to the source artifact or system record.
- A SHA-256 digest of the exact artifact, when the artifact is file-based.
- An observation timestamp in UTC.
- The reviewer identity and review timestamp for any item marked verified.

Do not place credentials, private keys, access tokens, personal data, or secret environment values in this repository. Store restricted evidence in an approved evidence system and reference its controlled identifier.

## Gate decision

The overall gate is `OPEN` unless every required control is recorded as `VERIFIED`, the evidence references are complete, and no critical finding remains unresolved. The local validator checks structural completeness only. It cannot attest to the truth, authenticity, availability, or sufficiency of external evidence.

## Local validation

Run:

```sh
python3 audit/validate_evidence.py audit/evidence-manifest.example.json
python3 -m unittest audit.test_validate_evidence
```

The example manifest intentionally remains incomplete. The validator should accept its structure while leaving every control open; structural validity is not audit acceptance. No cloud, blockchain, or deployment API is called by these commands.

## Operational safety

- No deployment is triggered by this framework.
- No AWS account, IAM role, Bitbucket variable, or cloud resource is modified.
- No blockchain wallet, Safe, signer, RPC, or transaction endpoint is invoked.
- No automatic approval, merge, or production release is granted.

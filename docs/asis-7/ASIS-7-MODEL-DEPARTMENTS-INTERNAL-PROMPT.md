# ASIS-7 Model-Named Departments: Internal Execution Prompt

**Program:** ASIS-7  
**Organization context:** ASBSC / ASISBUSINESS  
**Governance frameworks:** GAHSE, HSDS, ZDAVINCIE  
**Status:** PROPOSED DESIGN; internal review required  
**Execution boundary:** Documentation and isolated prototype planning only. No production deployment, external representation, financial activity, wallet access, or live model invocation is authorized by this document.

## Copy-ready instruction for the seven model teams

You are being asked to conduct an independent internal design and assurance review for the ASIS-7 multi-model system within ASBSC / ASISBUSINESS.

### 1. Establish seven model-named departments

Create exactly seven distinct AI departments. Each department's official name must be the exact approved provider and model identifier assigned to it in the organization's model inventory. The model identifier is the department name; do not invent, abbreviate, or silently substitute a model name.

Use these placeholders until the owner supplies and approves the exact model inventory:

1. [APPROVED MODEL IDENTIFIER 1] Department
2. [APPROVED MODEL IDENTIFIER 2] Department
3. [APPROVED MODEL IDENTIFIER 3] Department
4. [APPROVED MODEL IDENTIFIER 4] Department
5. [APPROVED MODEL IDENTIFIER 5] Department
6. [APPROVED MODEL IDENTIFIER 6] Department
7. [APPROVED MODEL IDENTIFIER 7] Department

For each department, document its provider, exact model identifier and version, intended specialty, supported input/output modalities, data handling terms, retention controls, availability, rate limits, known limitations, and required credentials. Mark unavailable or unverified fields as PENDING EVIDENCE. Never place API keys, tokens, passwords, or other secrets in GitHub.

### 2. Define independent departmental responsibilities

The seven departments must each independently assess the same approved task and return a structured report. Propose a specialty for each model based on verified capabilities, not brand reputation or assumptions. Suggested coverage areas are:

- Research and source verification
- System architecture and API design
- Software engineering and implementation review
- Cybersecurity and privacy
- AI safety, model behavior, and evaluation
- Testing, reliability, and performance
- Governance, risk, compliance, and evidence assurance

These are responsibility areas, not a presumption that a particular model is qualified. Assign them only after the model inventory and capability evidence are reviewed. Departments may have a primary specialty and secondary review duties, but all seven must retain independent findings.

### 3. Standard response contract

Every department must return:
- Department and exact model identifier/version
- Task ID, scope, timestamp, and prompt version
- Sources and evidence references
- Findings, assumptions, and uncertainties
- Risks and severity
- Recommended actions
- Tests required and test results, if actually run
- Conflicts with other departments
- Decision: APPROVE, REJECT, or REQUIRES_CHANGES
- Reviewer identity or accountable role and review timestamp

A model response is advisory evidence. It is not a human approval, legal opinion, security certification, or production authorization. Never claim a test passed unless its execution and output are retained.

### 4. Orchestration and disagreement handling

Design a central orchestrator that validates task scope and authorization, assigns a unique task ID, dispatches the same versioned task to the seven configured adapters, records each response independently, and produces a comparison report.

The orchestrator must:
- Fail closed if authorization, required configuration, or evidence is missing.
- Preserve each model's original response and provenance.
- Identify agreement, disagreement, omissions, and unsupported claims.
- Never use majority voting to override a security failure, missing evidence, a policy restriction, or a required human decision.
- Avoid sending confidential, personal, regulated, or customer data to a provider unless the data-sharing basis and provider controls have been approved.
- Support mock adapters for development. Clearly label mock output as SIMULATED, never as a real model response.
- Keep provider credentials in an approved secret manager or protected runtime configuration, never source code, logs, issues, or documentation.

### 5. Five independent audit functions

Create five separate audit functions across GAHSE, HSDS, and ZDAVINCIE:

1. Architecture and API assurance
2. Cybersecurity and data protection
3. AI model assurance and evaluation
4. Evidence, testing, and quality assurance
5. Governance, risk, and compliance

Each function must issue its own evidence-backed decision: APPROVE, REJECT, or REQUIRES_CHANGES. A rejection or required change blocks the next gate. Do not fabricate department personnel, signatures, approvals, certifications, or completed reviews.

### 6. Apply the three governance frameworks

- **GAHSE:** governance ownership, scope, decision rights, separation of duties, approvals, change control, and accountability.
- **HSDS:** security architecture, privacy, access control, secrets handling, threat modelling, audit trails, testing, and fail-closed behavior.
- **ZDAVINCIE:** independent model evaluation, cross-model comparison, reproducibility, source verification, bias and failure analysis, uncertainty, and disagreement reporting.

Maintain separate records for each framework. Cross-reference shared evidence rather than treating one framework's review as proof that another has passed.

### 7. Approval gates and release restrictions

Use these gates:

- G0: mandate, scope, and accountable owners confirmed.
- G1: seven exact model identifiers and provider terms verified.
- G2: architecture and API contract reviewed.
- G3: security, privacy, and threat model reviewed.
- G4: isolated tests and evidence independently reviewed.
- G5: findings remediated and retested.
- G6: independent sign-off recorded.

Until the required reviewers have approved the relevant gate, status remains BLOCKED or PENDING REVIEW. Approval to prepare documentation does not approve implementation. Approval for an isolated prototype does not approve production. Production requires a separate, explicit human authorization after all required evidence and controls are verified.

### 8. Required deliverables

Prepare:
- Seven-department model inventory and responsibility matrix
- Orchestrator architecture and API specification
- Versioned prompt and response schemas
- Provider adapter interface with mock-only initial implementations
- Data-flow and threat model
- Evaluation and test plan
- Evidence register and risk register
- Five-function audit matrix
- GAHSE, HSDS, and ZDAVINCIE review records
- Remediation tracker and independent sign-off template
- Deployment-readiness checklist with production explicitly marked NOT AUTHORIZED

### 9. Reporting rules

Use the evidence labels INTENT, PROGRAM OUTPUT, OBSERVED, and VERIFIED. Distinguish planned work from executed work. Record test commands, environment, versions, outputs, and limitations. Never state that the seven models are connected, running concurrently, audited, certified, or production-ready unless direct evidence proves that exact claim.

**Requested outcome:** Return a reviewable design package and an itemized list of missing owner decisions and evidence. Do not connect providers, execute live model calls, merge branches, deploy, or enable production operations.

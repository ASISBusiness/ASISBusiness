# ARCA Evidence Repository Cross-Reference Contract

**Status:** DESIGN / REPOSITORY TARGET PENDING  
**Owning evidence system:** ARCA / UKIS  
**Governance reference:** ASIS-7  
**Protocols:** GAHSE, HSDS, ZDAVINCIE  
**Manifest contract:** `arca-evidence-manifest-v1.0.0`

## 1. Repository boundary

The ARCA evidence package is maintained in a repository separate from the ASIS-7 governance documentation in this repository. This document is a pointer and interoperability contract only. It does not contain, mirror, or certify ARCA evidence records.

**ARCA repository URL:** PENDING OWNER-SUPPLIED URL OR REPOSITORY INITIALIZATION  
**ARCA repository commit pin:** PENDING  
**ARCA manifest path:** `evidence/manifest.json`  
**Manifest version:** `arca-evidence-manifest-v1.0.0`

Do not resolve the pending repository URL or commit pin by guessing. Once the repository is established, update this pointer through a reviewed change and pin an immutable commit SHA. A mutable branch name alone is not an evidence pin.

## 2. Immutable evidence identifiers

The following identifiers are the cross-repository lookup keys. They are not claims that the underlying artifacts exist, have been hashed, or have passed review.

| Domain | Evidence ID | Initial status |
|---|---|---|
| DOM-01 | `EVD-FIDE-DOM01-0001-000001` | DRAFT / NOT_REVIEWED |
| DOM-02 | `EVD-FIDE-DOM02-0001-000001` | DRAFT / NOT_REVIEWED |
| DOM-03 | `EVD-FIDE-DOM03-0001-000001` | DRAFT / NOT_REVIEWED |
| DOM-04 | `EVD-FIDE-DOM04-0001-000001` | DRAFT / NOT_REVIEWED |
| DOM-05 | `EVD-FIDE-DOM05-0001-000001` | DRAFT / NOT_REVIEWED |

The authoritative record content and current status, if and when published, reside only in the ARCA evidence repository. Consumers must resolve each ID against the pinned manifest and record at the pinned commit.

## 3. Verification and status rules

1. Do not copy mutable status claims from ARCA into ASIS-7 documentation as verified facts.
2. Do not treat placeholder or illustrative digest values as artifact hashes.
3. Compute SHA-256 only from the exact retained artifact bytes; record the artifact path and digest in the authoritative ARCA record.
4. Keep records at DRAFT / NOT_REVIEWED until real source artifacts are retained and hashed and the required review has occurred.
5. Preserve open gates and unresolved legal, security, signer, oracle, and independent-review dependencies. An open gate is not a pass.
6. A status promotion requires the ARCA schema and validator to pass, lineage and cycle checks to pass, the relevant artifact and execution output to be retained, and an independent review to be recorded.
7. No cross-reference, successful CI run, or model assessment alone grants production, certification, legal, financial, or operational authorization.

## 4. Self-contained ARCA validation

The ARCA repository owns and runs its evidence validation stack without requiring a checkout of this ASIS-7 repository. The expected ARCA-side components are:

- `schemas/arca-evidence-record-v1.json`
- `evidence/manifest.json`
- `evidence/DOM-01/` through `evidence/DOM-05/`
- `scripts/validate_arca_evidence.py`
- `tests/test_evidence_lineage.py`
- `.github/workflows/validate-arca-evidence.yml`

The ARCA repository should enforce schema validation and lineage tests in its own CI. The exact commands and CI status must be confirmed from the actual repository and retained run output before being reported as passed.

## 5. Independent protocol findings

Keep the three assurance streams separate and link their findings by immutable review or issue identifiers:

- **GAHSE:** governance, authorization, decision rights, and release-gate review.
- **HSDS:** security, data integrity, evidence handling, and fail-closed controls.
- **ZDAVINCIE:** model evaluation, independent cross-validation, and disagreement analysis.

Do not collapse these streams into a single approval or imply that one protocol's result substitutes for another.

## 6. ASIS-7 consumption rule

ASIS-7 may consume ARCA evidence only by referencing:

- the immutable evidence ID;
- manifest version `arca-evidence-manifest-v1.0.0`;
- the ARCA repository URL;
- the immutable commit SHA; and
- the authoritative record and artifact digest at that commit.

Until the repository URL and commit SHA are populated and independently checked, all ARCA references remain unresolved pointers and must be labeled accordingly.

---
**Control statement:** This document establishes a repository boundary and reference contract only. It does not create the ARCA repository, add ARCA evidence records, validate schemas, run tests, approve gates, or authorize production.

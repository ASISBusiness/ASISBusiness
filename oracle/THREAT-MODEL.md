# ASIS-RWA-001 Oracle Verification Threat Model

## Protected properties

- Observation is bound to the expected asset, chain, and asset reference.
- Unauthenticated, stale, future-dated, non-finalized, malformed, or
  contradictory observations cannot be accepted by this validation layer.
- Decimal values remain exact at the representation layer.
- Oracle data cannot authorize token lifecycle actions or bypass Safe policy.

## Threats and controls

| Threat | Control in this scaffold | Remaining requirement |
|---|---|---|
| Asset substitution | Exact identifier/reference comparison | Independently sourced asset registry |
| Wrong network | Exact chain ID comparison | Verify network identity at adapter boundary |
| Stale data | Maximum-age check | Product-specific heartbeat and deviation policy |
| Future timestamp | Reject future observations | Trusted clock and skew policy |
| Malformed/non-finite value | Decimal parsing and finite/positive check | Product-specific decimals and units |
| Spoofed provider | Requires upstream authentication attestation | Implement and review official provider authentication |
| Unfinalized/reorged state | Requires upstream finalized attestation | Network-specific finality verification |
| Replay/equivocation | Not implemented | Sequence/round IDs, deduplication, monotonicity and conflict policy |
| Compromised adapter | Trust boundary documented | Isolated credentials, code review, provenance and least privilege |

## Fail-closed acceptance

Any missing, invalid, unsupported, stale, contradictory, or unauthenticated
input must remain rejected. No fallback to cached values, guessed values,
alternate assets, or another network is permitted without an explicit reviewed
policy.

## Operational boundary

The verifier is a pure local validation function. It performs no network I/O
and has no signing, custody, wallet, transaction, deployment, or governance
capability. It cannot establish real-world asset ownership, reserve sufficiency,
legal enforceability, or the truth of provider data.

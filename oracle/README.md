# ASIS-RWA-001 Oracle and Asset Verification

## Status

Isolated implementation scaffold. It is not connected to Chainlink, a node,
RPC endpoint, wallet, Safe, custody provider, or production asset registry.
No live asset, reserve, NAV, ownership, or backing claim is made.

## Scope

This module validates an observation envelope supplied by a separately
reviewed provider adapter. It checks:

- Exact asset identifier, chain identifier, and asset reference binding.
- Explicit upstream source-authentication attestation.
- Finalized observation state.
- UTC timestamp, future-time rejection, and configurable freshness.
- Positive finite decimal values without binary floating-point conversion.

Every failed or ambiguous check rejects the observation. Rejection reason
codes are deterministic and suitable for audit logging.

## Critical trust boundary

`source_authenticated=True` is an assertion by the caller, not cryptographic
proof. It may only be set by an adapter after provider-specific authentication
has succeeded and has been independently reviewed. The current module does
not implement Chainlink signature verification, DON quorum verification,
Proof of Reserve verification, CCIP message verification, or on-chain reads.
Do not wire untrusted API responses directly into this field.

The `finalized` flag is likewise an upstream assertion. A production adapter
must define and verify finality semantics for its selected network and source.

## Explicit non-goals

- No wallet, private key, signer, Safe, or custody access.
- No transaction construction, signing, broadcast, token mint/burn/transfer,
  redemption, settlement, or production deployment.
- No automatic governance approval or modification of the existing
  ASIS-RWA-001 7-of-12 Safe threshold.
- No changes to existing contracts, ledger balances, or asset records.
- No claim that an oracle observation proves legal ownership or asset backing.

## Local tests

From the repository root:

```sh
PYTHONPATH=oracle python3 -m unittest discover -s oracle/tests -v
```

The tests use fixed synthetic observations and no network access. They have
not been executed as part of this repository write operation.

## Required next review before any live adapter

1. Select and document the exact Chainlink product, supported network, feed
   or service, official interface, authentication model, and service terms.
2. Obtain the exact ASIS-RWA-001 asset registry schema and chain/contract
   identity from controlled project evidence.
3. Specify provider-specific authenticity and finality verification.
4. Threat-model replay, equivocation, stale data, source compromise, clock
   skew, decimals/units, asset substitution, and chain reorganization.
5. Independently review adapter code and tests before any live read integration.
6. Keep all transaction and production capabilities disabled unless separately
   authorized through existing governance and deployment gates.

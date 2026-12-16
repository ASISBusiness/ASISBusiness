# Teku 26.12.0 — Gnosis Mainnet Readiness Gate

**Status:** PREPARATION ONLY — NOT APPROVED FOR PRODUCTION  
**Target:** Gnosis Mainnet (execution/deposit chain ID 100)  
**Teku release:** 26.12.0  
**Scope:** Consensus-client release assessment and deployment prerequisites

## 1. Repository and change boundary

This document is a readiness record only. It does not install or run Teku, create cloud resources, change AWS or Bitbucket settings, configure a live node, import validator keys, submit deposits, sign messages, or enable validator duties.

The parent branch `oidc-migration` contains a CloudFormation deployment gate, not a Teku node service. The repository currently has no Teku container definition, Kubernetes workload, systemd unit, node configuration, execution-client service, or validator service. A deployment target and ownership model must be selected and reviewed before implementation.

## 2. Upstream release evidence

Official release: https://github.com/Consensys-Incorporated/teku/releases/tag/26.12.0

- Release tag: `26.12.0`
- Tag object: `26cb3cb57f780258c37192111f46fcc2a183367d`
- Tagged commit: `8b55f25bfb50983ba949e70881c0f7eaae4d3ddc`
- Tagged commit signature: GitHub API reports `verified=true`, reason `valid`.
- Annotated tag signature: GitHub API reports `verified=false`, reason `unsigned`. Do not describe the tag itself as signed.
- Release asset: `teku-26.12.0.tar.gz`
- Upstream asset SHA-256 digest (GitHub release metadata): `770fcb8f86d3d6a07f86b72ff4ce2f5796b0f7e5f13a0b446e203253027a9ece`
- Docker image tag advertised upstream: `consensys/teku:26.12.0`. A registry image digest has not been independently recorded here; production must pin and verify an immutable digest rather than relying on a mutable tag.

The upstream release describes 26.12.0 as a recommended update containing improvements and bug fixes.

## 3. Release changes requiring compatibility review

Before adopting this version, inspect all deployment arguments, config files, monitoring consumers, and Beacon API clients for these upstream changes:

1. `GET /eth/v1/beacon/blobs/{block_id}` returns HTTP 404 when not every requested blob is available. A block with no blobs still returns 200 with an empty list.
2. `--force-clear-db` no longer preserves the deleted database's storage mode. If used without an explicit `--data-storage-mode`, the recreated database uses `minimal`. Do not use this destructive option as part of an upgrade.
3. Beacon API error item `index` values are JSON numbers, not strings.
4. Teku is no longer published to Cloudsmith. Use the official GitHub release assets, Docker Hub, or Maven Central.
5. The old development option `--Xdata-storage-rocksdb-blob-db-enabled` is removed; the replacement is `--data-storage-rocksdb-blob-db-enabled`.
6. The old development option `--Xrest-api-light-client-enabled` is removed. Light-client REST endpoints are controlled by `--Xlight-client-server-enabled` together with `--rest-api-enabled`.
7. The new `clear-database` subcommand deletes beacon-chain database files. It is not an upgrade step and must not be run against production data during rollout.
8. RocksDB BlobDB is enabled by default for newly created databases; existing databases retain their creation mode.

The release also includes fork-choice queue handling, database shutdown/recovery, validator lookup, gossip validation, and Gloas-related fixes. Validate the complete upstream release notes against the actual deployment profile before approval.

## 4. Gnosis Mainnet network identity

The supplied Gnosis documentation and the canonical Gnosis Chain configuration identify:

- Network name: `gnosis`
- Preset: `gnosis`
- Execution/deposit chain ID: `100`
- Deposit network ID: `100`
- Genesis fork version: `0x00000064`
- Slot duration: 5 seconds
- Deposit contract: `0x0B98057eA310F4d31F2a452B414647007d1645d9`
- Fulu fork version: `0x06000064`
- Fulu fork epoch in the retrieved configuration: `1714688`

Canonical network configuration repository: https://github.com/gnosischain/configs/

**Required before deployment:** resolve and record an immutable commit for the Gnosis configuration and obtain the matching genesis material and bootnode configuration from that same reviewed revision. Do not deploy from an unpinned `main` branch URL. Verify Teku's supported custom-network configuration mechanism and exact CLI syntax against the selected Teku binary; this document does not assume that a network alias or command-line flag is supported.

## 5. Architecture prerequisites

The following information is not present in this repository and must be supplied and reviewed before writing a runnable deployment:

- Hosting target: VM/systemd, Docker Compose, Kubernetes, or another explicitly selected platform.
- Execution client and version, its authenticated Engine API endpoint, and JWT-secret delivery mechanism.
- Gnosis consensus configuration revision, genesis file, bootnodes, and checkpoint-sync source.
- Persistent storage location, capacity, backup/restore process, and explicitly selected data-storage mode.
- Network ingress/egress policy, P2P ports, firewall ownership, and RPC/API exposure policy.
- Monitoring destination, alert thresholds, log retention, and on-call ownership.
- Whether this is a beacon node only or whether a separately governed validator client is in scope.

Do not expose authenticated Engine API, validator/key-manager APIs, metrics, or administrative endpoints publicly. Keep credentials outside Git and use the hosting platform's secret-management facility.

## 6. Validator and signing safeguards

This readiness branch does not configure validator keys or activate validator duties. If validator operation is separately proposed, require an independent review of key custody, signer isolation, slashing-protection export/backup/restore, doppelganger detection, and duplicate-validator prevention. Never copy private keys, password files, JWT secrets, or slashing-protection databases into this repository.

A beacon-client upgrade is not permission to activate validators, make deposits, or move assets. Those are separate decisions and are outside this change.

## 7. Required validation gates

| Gate | Evidence required | Current status |
|---|---|---|
| T1 — Release provenance | Recheck release metadata, commit signature, asset digest, and immutable container digest | PARTIAL — commit verified; tag unsigned; container digest not recorded |
| T2 — Network configuration | Pinned Gnosis config commit, matching genesis/bootnodes, Teku config compatibility | OPEN |
| T3 — Execution layer | Named execution client, Engine API compatibility, protected JWT delivery | OPEN |
| T4 — Storage and recovery | Existing storage mode identified; consistent backup and restore rehearsal | OPEN |
| T5 — API compatibility | Blob 404 handling and numeric error-index parsing tested | OPEN |
| T6 — Runtime compatibility | Removed flags checked; exact binary/JDK/container runtime tested | OPEN |
| T7 — Staging | Isolated Gnosis-compatible staging node, sync, restart, metrics, and recovery evidence | OPEN |
| T8 — Production change control | Reviewed deployment plan, maintenance/rollback plan, approvers, and explicit authorization | OPEN |

No gate is considered passed merely because a configuration file was written. Preserve command output, test reports, timestamps, artifact digests, and the exact source commit for each executed validation.

## 8. Rollback and recovery requirements

- Preserve the currently deployed Teku version, configuration, database backup, and storage-mode metadata before any upgrade.
- Test restoration from backup on an isolated environment before scheduling production work.
- Keep the prior binary/container digest and deployment configuration available.
- Do not assume that downgrading a database modified by a newer Teku release is safe. Obtain and test the upstream-supported recovery procedure for the actual database version.
- Define explicit abort conditions for sync lag, peer connectivity, execution-layer disconnection, database errors, missed duties (if validators are ever separately authorized), and monitoring gaps.
- Do not delete, clear, or recreate a production database as a routine rollback measure.

## 9. Current decision

**Production deployment: WITHHELD.**  
**Validator activation or signing: NOT AUTHORIZED.**  
**AWS/Bitbucket changes: NONE.**  
**Live node changes: NONE.**

Next implementation step is to select the hosting platform and execution client, then build a non-production deployment package with pinned upstream artifacts and automated configuration/API checks. Only after staging evidence and independent review should a separate production change request be considered.

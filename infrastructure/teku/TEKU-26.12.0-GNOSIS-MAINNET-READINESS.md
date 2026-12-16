# Teku 26.12.0 — Gnosis Mainnet Readiness Gate

**Status:** PREPARATION ONLY — NOT APPROVED FOR PRODUCTION  
**Target:** Gnosis Mainnet (execution/deposit chain ID 100)  
**Teku release:** 26.12.0  
**Scope:** Consensus-client release assessment and deployment prerequisites

## 1. Repository and change boundary

This readiness record and its companion Docker Compose package are preparation artifacts only. They do not install or run Teku, create cloud resources, change AWS or Bitbucket settings, configure a live node, import validator keys, submit deposits, sign messages, or enable validator duties.

The parent branch `oidc-migration` contains a CloudFormation deployment gate, not a Teku node service. This feature branch now contains a non-production Docker Compose package under `infrastructure/gnosis-node/`. It is a fail-closed preparation package: immutable image digests and release provenance remain unresolved, and no runtime validation or node start has been performed. No Kubernetes workload, systemd unit, or validator service is included.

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

**Recorded in the companion package:** immutable Gnosis configuration revision `2dd5746292ca298ae0695f1ee221098074574e04` and the blob identities for `config.yaml`, `genesis.json`, `genesis.ssz`, and both bootnode files. Do not deploy from an unpinned `main` branch URL. The Compose package uses built-in `gnosis` network selectors; client configuration equivalence against this pinned revision remains unverified and must be tested before staging.

## 5. Architecture prerequisites

Docker Compose has been selected for the non-production package under `infrastructure/gnosis-node/`. The package is a fail-closed preparation artifact, not an approved runtime deployment.

The following items remain open before any staging start:

- Execution client: Erigon v3.8.3 is the candidate release; its immutable container digest and exact runtime compatibility remain unverified.
- Consensus client: Teku 26.12.0 is intended; its release publication timestamp has been normalized to Eastern Time and confirmed against the GitHub Releases API; its immutable Docker image digest remains unresolved.
- Network identity: a pinned Gnosis configuration revision and source blob identities are recorded in the companion package README; built-in client configuration equivalence and checkpoint-sync trust remain unverified.
- Storage: local persistent bind mounts and pruning modes are specified; host capacity, filesystem, backup/restore and recovery remain unverified.
- Network: P2P ports and loopback-only RPC/REST bindings are specified; host firewall, public-IP/NAT and advertised-address ownership remain unverified.
- Monitoring: metrics are enabled but not published to the host; monitoring destination, alert thresholds, retention and on-call ownership remain open.
- Scope: beacon node only. No validator client or validator duties are included.

Do not expose authenticated Engine API, validator/key-manager APIs, metrics, or administrative endpoints publicly. Keep credentials outside Git and use the host secret file with owner-only permissions.

## 6. Validator and signing safeguards

This readiness branch does not configure validator keys or activate validator duties. If validator operation is separately proposed, require an independent review of key custody, signer isolation, slashing-protection export/backup/restore, doppelganger detection, and duplicate-validator prevention. Never copy private keys, password files, JWT secrets, or slashing-protection databases into this repository.

A beacon-client upgrade is not permission to activate validators, make deposits, or move assets. Those are separate decisions and are outside this change.

## 7. Required validation gates

| Gate | Evidence required | Current status |
|---|---|---|
| T1 — Release provenance | Verify Erigon/Teku immutable image digests and release provenance | PARTIAL — release metadata recorded; Teku timestamp reconciled to Eastern Time; both Docker image digests absent |
| T2 — Network configuration | Pinned Gnosis config commit, matching genesis/bootnodes, client configuration equivalence | PARTIAL — config source revision/blob identities recorded; client equivalence not tested |
| T3 — Execution layer | Erigon external-CL mode, Engine API compatibility, protected JWT delivery | PARTIAL — Compose definition prepared; runtime/Engine API test not performed |
| T4 — Storage and recovery | Explicit Erigon/Teku storage modes, persistent directories, backup/restore rehearsal | PARTIAL — local bind mounts and modes specified; capacity and recovery test open |
| T5 — API compatibility | Teku Beacon API changes and EL/CL Engine API compatibility tested | OPEN |
| T6 — Runtime compatibility | Exact binary/image digests, CLI flags, host runtime and platform tested | OPEN |
| T7 — Staging | Isolated Gnosis node start, sync, restart, metrics and recovery evidence | OPEN — no containers started |
| T8 — Production change control | Independent review, lifecycle/rollback plan, approvers and explicit authorization | OPEN |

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

The non-production Docker Compose package and a test-only GitHub Actions workflow have been prepared under `infrastructure/gnosis-node/` and `.github/workflows/gnosis-node-contract.yml`. The static contract suite passed 7/7 assertions in a temporary local mirror of the fetched sources; shell syntax, Python syntax, and Compose YAML structural checks also passed. Docker Compose CLI validation and a GitHub Actions run have not yet been observed. The Teku publication timestamp was reconciled by timezone normalization against the GitHub Releases API. Remaining steps are to independently resolve both Docker image digests and verify CLI/Engine API compatibility. A separate approval is required before any isolated staging node is started.


## 10. Architecture decision addendum — Erigon + Teku

**Decision:** Erigon is the selected execution client for the non-production pairing with Teku 26.12.0. This supersedes the earlier open execution-client selection. The selection is based on Gnosis Chain's current operator documentation, which identifies Nethermind as holding a supermajority client position and explicitly suggests considering Erigon. Gnosis documentation lists Erigon as a supported execution client and Teku as a supported consensus client.

Evidence:
- Gnosis execution-client guidance: https://docs.gnosis.io/node/manual/execution/nethermind
- Gnosis Erigon guide: https://docs.gnosis.io/node/manual/execution/erigon
- Gnosis interactive guide (execution and consensus client choices): https://docs.gnosis.io/node/manual
- Erigon external-consensus guidance: https://docs.erigon.tech/staking/external-consensus-client-as-validator
- Erigon CLI reference: https://docs.erigon.tech/fundamentals/configuring-erigon

### 10.1 Required Erigon pairing behavior

Erigon enables its embedded consensus client, Caplin, by default. Because this architecture intentionally uses Teku as the separate consensus client, Erigon must be configured for an external consensus client using `--externalcl`. Do not run Erigon's embedded Caplin and Teku as competing consensus layers for this node.

The Erigon external-consensus configuration must be validated against the exact pinned Erigon release. At minimum, confirm:
- `--externalcl` is active.
- The Engine API endpoint is bound only to the private node network or loopback as appropriate.
- JWT authentication is enabled and the same secret is mounted read-only into Erigon and Teku through the host secret manager.
- The Engine API is not exposed to the public internet.
- The Erigon data directory and pruning mode are explicit and persistent.
- Teku uses the reviewed Gnosis network configuration, matching genesis material, and reviewed checkpoint-sync source.

The official Erigon documentation describes the Engine API as the external consensus client's authenticated communication path and documents JWT authentication. Do not copy example settings that bind the Engine API to `0.0.0.0` unless a separately reviewed private-network boundary requires it.

### 10.2 Version and artifact pinning

**Erigon candidate: v3.8.3.** GitHub release metadata identifies tagged commit `0c8ba465bd6377e548dc7ab573adb43c1d6f0cd0` and reports the release as recommended. The Linux amd64 tarball SHA-256 is `86281aa7b1f1829e46d2ee3244a74bf075c4978bc83c5e7621f93a0c59c1f704`. This is an archive digest, not a Docker image digest. The image digest remains unresolved. Do not use `latest`, a floating tag, or an unpinned image.

The Erigon docs list Gnosis Mainnet as `--chain=gnosis` and document external consensus mode. The exact v3.8.3 CLI, Engine API method compatibility with Teku 26.12.0, and the container runtime remain to be tested.

### 10.3 Gnosis EEZ transition lifecycle constraint

Gnosis documentation states that Gnosis Chain continues as a proof-of-stake Layer 1 until the mainnet fork. Before activation, RPC/archive node operators continue running both execution and consensus clients. After activation, the execution client remains and the consensus-layer client is no longer needed. The current official timeline page does not publish a mainnet activation date; a Gnosis Q3 2026 report describes a Spring 2027 relaunch target. Treat that target as planning context, not a confirmed activation date.

Evidence:
- Operator transition instructions: https://docs.gnosis.io/validators/eez-transition
- Official transition timeline: https://docs.gnosis.io/eez/timeline
- Gnosis Q3 2026 report: https://forum.gnosis.io/t/gnosis-ltd-quarterly-report-q3-2026/12871

Consequences for this implementation:
- Treat Teku + Erigon as a transitional Gnosis Chain L1 node architecture, not an assumed long-lived post-fork architecture.
- Keep the Teku service separable so it can be retired under a future, separately approved transition plan.
- Preserve the Erigon execution data and verify the post-fork execution-client compatibility path before the fork.
- Do not assume today's Gnosis L1 genesis, bootnodes, Engine API assumptions, or node topology automatically describe Gnosis EEZ after activation.
- Add a pre-fork review gate for official activation parameters, migration instructions, client support, RPC behavior, and data-retention requirements.
- No automatic shutdown, upgrade, migration, or service removal is authorized by this document.

### 10.4 Revised gate statuses

| Gate | Updated evidence requirement | Status |
|---|---|---|
| T1 — Release provenance | Teku publication metadata and Erigon/Teku immutable image digests independently verified | PARTIAL — Erigon and Teku release metadata recorded; Teku publication timestamp normalized to Eastern Time; both image digests absent |
| T2 — Network configuration | Immutable Gnosis config revision, matching genesis/bootnodes, client configuration equivalence | PARTIAL — source revision/blob identities recorded; equivalence not tested |
| T3 — Execution layer | Erigon v3.8.3 candidate, `--externalcl`, JWT-protected Engine API and Teku/Erigon compatibility | PARTIAL — Compose definition prepared; runtime test open |
| T4 — Storage and recovery | Explicit pruning modes, persistent storage, backup and restore rehearsal | PARTIAL — bind mounts/modes specified; capacity and recovery test open |
| T5 — API compatibility | Teku 26.12.0 Beacon API changes and EL/CL Engine API compatibility tested | OPEN |
| T6 — Runtime compatibility | Exact image digests, CLI flags, host runtime and platform tested | OPEN |
| T7 — Staging | Isolated Gnosis node start, sync, restart, metrics and recovery evidence | OPEN — no containers started |
| T8 — Production change control | Independent review, lifecycle/rollback plan, approvers and explicit authorization | OPEN |

**Architecture selection is not a gate pass.** No staging sync, runtime compatibility test, Engine API handshake, or production approval is claimed by this decision.


## 11. Docker Compose package preparation record

**Package path:** `infrastructure/gnosis-node/`  
**Target architecture:** Erigon execution client + Teku beacon node, Gnosis Mainnet, non-validator only.  
**Operating mode:** PREPARATION ONLY; no container pull, start, sync, or deployment performed.

Files prepared:
- `docker-compose.yml` — Erigon external-consensus mode, Teku beacon node, JWT secret mount, persistent local bind mounts, private Engine API, loopback-only JSON-RPC/Beacon REST, P2P mappings.
- `.env.example` — fail-closed digest placeholders and local UID/GID/platform settings.
- `scripts/prepare-local.sh` — local JWT generation and private data-directory setup; refuses to overwrite an existing secret.
- `scripts/validate-staging.sh` — local input checks and Docker Compose configuration validation only.
- `scripts/check-health.py` — read-only loopback health probes for Erigon chain ID 100 and Teku liveness/sync API.
- `tests/test_contract.py` — static configuration safety assertions.
- `.github/workflows/gnosis-node-contract.yml` — test-only workflow; runs static tests, shell/Python syntax checks, and the fail-closed Compose preflight with dummy digests; no deployment permissions or container start.
- Root `.gitignore` — ignores local `.env` and `.local/` secrets/data.

**Fail-closed artifact policy:** the Compose file requires full `repository@sha256:<64-hex>` image references. The example file contains placeholders, and the preflight rejects placeholders and mutable tags. The Erigon release tarball checksum does not substitute for an image digest. The Teku GitHub Releases API reports `created_at=2026-12-15T23:12:12Z` and `published_at=2026-12-16T00:10:33Z` (UTC). Both timestamps fall on December 15, 2026 in `America/New_York` (18:12:12 EST and 19:10:33 EST, respectively). The apparent one-day discrepancy was a UTC-versus-Eastern calendar-date difference, not evidence of a future-dated release. The release metadata and asset SHA-256 were re-fetched from the official GitHub Releases API. The Docker Hub image digest remains unverified and must be independently recorded before image approval.

**Network boundary:** Engine API port 8551 is not published to the host. Erigon JSON-RPC 8545 and Teku REST 5051 are loopback-only. Metrics are not host-published. P2P ports are mapped to the configured bind IP and require a separately reviewed host firewall/NAT policy.

**Validation evidence status:**
- Repository files committed and re-fetched: VERIFIED.
- Static contract suite: 7/7 assertions PASS in a temporary local mirror of the fetched Compose/test definitions.
- Shell syntax checks: PASS for both shell scripts.
- Python syntax check: PASS for the complete health probe.
- Compose YAML parse and structural checks: PASS using a local YAML parser.
- GitHub Actions workflow YAML parse and non-deploying structure: PASS using a local YAML parser.
- Docker Compose CLI schema/config validation: NOT RUN; Docker CLI is unavailable in this execution environment.
- GitHub Actions run for the current branch head: no run returned by the repository query at verification time.
- Image pulls: NOT PERFORMED.
- Container start or Gnosis sync: NOT PERFORMED.
- Engine API handshake, Beacon API behavior, restart, backup/restore, and recovery tests: NOT PERFORMED.

**Decision:** package preparation is recorded; staging start remains NOT AUTHORIZED; production deployment remains WITHHELD; validator activation/signing/deposits remain NOT AUTHORIZED.


## 12. Release timestamp reconciliation addendum — 2026-12-15

The official GitHub Releases API record for Teku tag `26.12.0` was re-fetched during this review. It reports `created_at=2026-12-15T23:12:12Z` and `published_at=2026-12-16T00:10:33Z`. On December 15, New York observes Eastern Standard Time (UTC−05:00), so these normalize to `2026-12-15 18:12:12 EST` and `2026-12-15 19:10:33 EST`. The earlier date-only comparison incorrectly treated the UTC calendar date as the local calendar date. **Timestamp discrepancy: RECONCILED by timezone normalization.** The GitHub API release asset record also confirms the `teku-26.12.0.tar.gz` SHA-256 `770fcb8f86d3d6a07f86b72ff4ce2f5796b0f7e5f13a0b446e203253027a9ece`. This is an archive digest, not a Docker image digest. The Teku Docker image digest and Erigon v3.8.3 Docker image digest remain **OPEN / NOT VERIFIED**; no image pull was performed. Release provenance is therefore PARTIAL, not passed.

Evidence source: official GitHub Releases API record for `Consensys-Incorporated/teku`, tag `26.12.0`, fetched 2026-12-15. No container registry digest was inferred from a release asset checksum.


## 13. Registry digest verification attempt — 2026-12-15

The public Docker Hub repository pages for `consensys/teku` and `erigontech/erigon` were reviewed. The available indexed page data exposed only a shortened digest for a moving `latest`/`main-latest` tag, not the full manifest digest for the exact release tags `26.12.0` and `v3.8.3`. The Docker Registry API documentation confirms that a manifest digest is obtained from the registry manifest endpoint and that the `Docker-Content-Digest` response header identifies it. A registry-authenticated exact-tag manifest/HEAD verification was not performed in this environment. Accordingly:

- `consensys/teku:26.12.0`: exact manifest digest **NOT VERIFIED**.
- `erigontech/erigon:v3.8.3`: exact manifest digest **NOT VERIFIED**.
- No shortened search-result digest or archive checksum has been promoted to a Compose image reference.
- Both fail-closed placeholders remain in `docker-compose.yml`; no image pull or container start was performed.

This is an evidence limitation, not proof that either tag is absent. The next evidence step is an authorized operator's read-only registry manifest inspection for the exact tags and target platform, preserving the full registry response, media type, platform manifest digest, and (if multi-platform) index digest. Until that evidence is reviewed, T1 remains PARTIAL and staging remains NOT AUTHORIZED.

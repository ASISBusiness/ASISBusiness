# Gnosis Mainnet — Erigon + Teku staging package

**Status: PREPARATION ONLY.** This package is not production-approved and has not been run against Gnosis Mainnet.

## Scope and safety boundary

This Docker Compose package describes a non-validator Gnosis Mainnet node using Erigon as the execution client and Teku as the consensus client. It intentionally contains no validator service, validator keystores, password files, signing configuration, deposit workflow, or transaction-submission automation.

The package has not been started, synced, or deployed by this repository change. The preflight script only validates local inputs and renders the Compose model; it does not pull images or start containers.

## Selected software

- Erigon: candidate release `v3.8.3`, Gnosis chain `--chain=gnosis`, external consensus mode `--externalcl`.
- Teku: intended release `26.12.0`, Gnosis network `--network=gnosis`.
- Gnosis execution chain ID: `100`.
- Engine API: private Compose network only, JWT-authenticated on port `8551`.

Erigon's v3.8.3 release is marked recommended by upstream. Its GitHub release asset metadata records the Linux amd64 archive SHA-256 as `86281aa7b1f1829e46d2ee3244a74bf075c4978bc83c5e7621f93a0c59c1f704`; the tagged commit is `0c8ba465bd6377e548dc7ab573adb43c1d6f0cd0`. This archive checksum is not a Docker image digest.

**Image digests are intentionally not guessed.** Both `ERIGON_IMAGE` and `TEKU_IMAGE` must be replaced with full `repository@sha256:<64-hex>` references in the local, ignored `.env` file. The preflight rejects mutable tags and placeholders.

The official Teku GitHub Releases API record reports `created_at=2026-12-15T23:12:12Z` and `published_at=2026-12-16T00:10:33Z` (UTC). Both timestamps normalize to December 15, 2026 in New York (EST): 18:12:12 and 19:10:33, respectively. The apparent one-day discrepancy was a UTC-versus-Eastern calendar-date difference and is recorded as RECONCILED in the readiness document. The official release asset SHA-256 is recorded there as well; it is not a Docker image digest. The Teku and Erigon Docker registry manifest digests remain unverified. Do not replace placeholders, pull images, or run the stack until exact registry digests and provenance are independently verified.

## Gnosis configuration provenance

Canonical Gnosis configuration repository: https://github.com/gnosischain/configs

Reviewed source revision: `2dd5746292ca298ae0695f1ee221098074574e04`

Relevant blob identities at that revision:

| File | Git blob SHA |
|---|---|
| `mainnet/config.yaml` | `e24c7f2f36d31edee50095e81e3685089e3de9b9` |
| `mainnet/genesis.json` | `acc2a8112ea25166020989514936a98b6a0c8f88` |
| `mainnet/genesis.ssz` | `09524f554a34d93a1b358f28f91597f0043a4045` |
| `mainnet/bootnodes.yaml` | `31d3e54b0827f61229e66c28652fd7d6948f30f9` |
| `mainnet/bootnodes_execution.yaml` | `a33d7d74f544094ff0dcc2e22e343f0d48c14cab` |

This Compose profile uses the clients' built-in Gnosis network selection (`--chain=gnosis` and `--network=gnosis`); it does not download network files from a floating branch at startup. The pinned config revision above is recorded as independent provenance evidence. Before staging, compare the built-in client network definitions against the reviewed Gnosis revision and preserve the comparison output.

## Network exposure model

- Erigon Engine API `8551`: not published to the host; reachable only on the private Compose bridge network by Teku.
- Erigon JSON-RPC `8545`: published only on host loopback (`127.0.0.1`).
- Teku Beacon REST API `5051`: published only on host loopback (`127.0.0.1`).
- Teku metrics `8008`: not published to the host.
- Erigon P2P `30303/tcp` and `30303/udp`; Teku P2P `9000/tcp` and `9000/udp`: published on `P2P_BIND_IP`, default `0.0.0.0`. Configure the host firewall and public-IP/NAT rules deliberately. Do not open RPC, REST, metrics, or Engine API ports publicly.

The JWT file is mounted read-only as a Compose secret. It must be generated locally and must never be committed or pasted into logs/issues. The local secret file is owner-readable only. Both containers run as the configured `PUID:PGID`, and the secret must be owned by that UID. The data directories are bind-mounted from `.local/data/` so the same unprivileged host UID can write persistent data.

## Local preparation and preflight

From this directory:

1. Run `bash scripts/prepare-local.sh`. It creates `.env` if absent, sets `PUID` and `PGID` to the current host user's numeric IDs, creates private data directories, and generates a random local Engine API JWT secret. It refuses to overwrite an existing secret.
2. Replace both image placeholders in `.env` with verified immutable image digests.
3. If `.env` already existed, set `PUID=$(id -u)` and `PGID=$(id -g)` on a Linux host so the containers can read the secret and write their bind-mounted data directories. Review the P2P bind address and platform.
4. Run `bash scripts/validate-staging.sh`.

The preflight requires Docker Compose v2 and Python 3. It verifies image reference syntax, secret location/ownership/permissions/format, required local data directories, and Compose configuration. It does not pull, start, sync, deploy, or change infrastructure. The test-only workflow `.github/workflows/gnosis-node-contract.yml` runs the static contract suite, shell/Python syntax checks, and a Compose model render with dummy digests; it has no deployment or container-start steps.

To obtain candidate registry manifest digests for independent review, inspect the exact version tags with your trusted registry tooling, for example:

- `docker buildx imagetools inspect docker.io/erigontech/erigon:v3.8.3`
- `docker buildx imagetools inspect docker.io/consensys/teku:26.12.0`

Record the selected platform manifest digest (or a verified multi-platform index digest) and provenance in the evidence register. Do not copy a shortened digest from a search snippet.

## Read-only health checks after a separately approved staging start

After an authorized operator starts the isolated staging stack, run:

```sh
python3 scripts/check-health.py
```

The script checks Erigon JSON-RPC chain ID `0x64`, Teku liveness, and the Beacon API syncing endpoint through loopback-only host ports. Liveness does not prove sync completion, peer quality, finality, or production readiness.

## Required gates before any staging start

1. Reconcile Teku release publication timestamp and independently verify both immutable image digests.
2. Review Erigon v3.8.3 and Teku 26.12.0 compatibility, including Engine API method support.
3. Compare built-in network definitions with the pinned Gnosis config revision and verify checkpoint-sync trust assumptions.
4. Review host CPU architecture, storage sizing, filesystem, backup/restore, and pruning consequences.
5. Review firewall rules and P2P advertised address/NAT behavior.
6. Approve isolated staging start and define sync, restart, recovery, monitoring, and abort evidence.

**No staging start is authorized by the creation of these files. Production remains WITHHELD. Validator activation, signing, deposits, and asset movement remain NOT AUTHORIZED.**

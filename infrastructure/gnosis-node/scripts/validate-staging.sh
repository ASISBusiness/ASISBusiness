#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v docker >/dev/null 2>&1; then
  printf '%s\n' "ERROR: Docker CLI is not installed." >&2
  exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
  printf '%s\n' "ERROR: Docker Compose v2 is required." >&2
  exit 1
fi
if [[ ! -f .env ]]; then
  printf '%s\n' "ERROR: .env is missing. Run scripts/prepare-local.sh, then edit .env." >&2
  exit 1
fi

python3 - <<'PY'
from pathlib import Path
import re
import stat
import sys

env_path = Path(".env")
values = {}
for raw in env_path.read_text(encoding="utf-8").splitlines():
    line = raw.strip()
    if not line or line.startswith("#"):
        continue
    if "=" not in line:
        raise SystemExit(f"ERROR: malformed .env line: {line!r}")
    key, value = line.split("=", 1)
    values[key.strip()] = value.strip().strip('"').strip("'")

for key, repo in (
    ("ERIGON_IMAGE", r"(?:docker\.io/)?erigontech/erigon"),
    ("TEKU_IMAGE", r"(?:docker\.io/)?consensys/teku"),
):
    value = values.get(key, "")
    if not re.fullmatch(repo + r"@sha256:[0-9a-f]{64}", value):
        raise SystemExit(f"ERROR: {key} must be a full immutable sha256 image reference; tags/placeholders are rejected.")

secret_value = values.get("JWT_SECRET_FILE", "")
if not secret_value:
    raise SystemExit("ERROR: JWT_SECRET_FILE is required.")
secret_path = Path(secret_value)
if secret_path.is_absolute():
    raise SystemExit("ERROR: JWT_SECRET_FILE must be a repository-relative path under .local/secrets/.")
resolved = secret_path.resolve()
allowed = (Path(".local/secrets").resolve(),)
if not any(resolved.parent == base for base in allowed):
    raise SystemExit("ERROR: JWT_SECRET_FILE must be directly inside .local/secrets/.")
if not resolved.is_file():
    raise SystemExit("ERROR: JWT secret file is missing. Run scripts/prepare-local.sh.")
for key in ("PUID", "PGID"):
    if not values.get(key, "").isdigit():
        raise SystemExit(f"ERROR: {key} must be a numeric host UID/GID.")
if resolved.stat().st_uid != int(values["PUID"]):
    raise SystemExit("ERROR: JWT secret owner UID must match PUID used by both containers.")
mode = stat.S_IMODE(resolved.stat().st_mode)
if mode & 0o077:
    raise SystemExit("ERROR: JWT secret permissions are too broad; require owner-only permissions (0400 or 0600).")
secret = resolved.read_text(encoding="ascii").strip()
if not re.fullmatch(r"[0-9a-fA-F]{64}", secret):
    raise SystemExit("ERROR: JWT secret must contain exactly 32 bytes encoded as 64 hexadecimal characters.")
for data_dir in (Path(".local/data/erigon"), Path(".local/data/teku")):
    if not data_dir.is_dir():
        raise SystemExit(f"ERROR: persistent data directory is missing: {data_dir}. Run scripts/prepare-local.sh.")
    if data_dir.stat().st_uid != int(values["PUID"]):
        raise SystemExit(f"ERROR: persistent data directory owner UID must match PUID: {data_dir}")
print("Local environment, persistent directories, and JWT secret checks: PASS")
PY

docker compose --env-file .env config --quiet
printf '%s\n' "Docker Compose configuration validation: PASS"
printf '%s\n' "PRE-FLIGHT ONLY: no image pull, container start, sync, deployment, or production change was performed."

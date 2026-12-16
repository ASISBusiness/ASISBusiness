#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v openssl >/dev/null 2>&1; then
  printf '%s\n' "ERROR: openssl is required to generate the local Engine API JWT secret." >&2
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' "ERROR: python3 is required to initialize the local environment file." >&2
  exit 1
fi

mkdir -p .local/secrets .local/data/erigon .local/data/teku
chmod 700 .local .local/secrets .local/data .local/data/erigon .local/data/teku

if [[ -e .local/secrets/jwt.hex ]]; then
  printf '%s\n' "REFUSED: .local/secrets/jwt.hex already exists; it will not be overwritten." >&2
  exit 2
fi

umask 077
openssl rand -hex 32 > .local/secrets/jwt.hex
chmod 400 .local/secrets/jwt.hex

if [[ ! -f .env ]]; then
  cp .env.example .env
  chmod 600 .env
  python3 - "$(id -u)" "$(id -g)" <<'PY'
from pathlib import Path
import sys

uid, gid = sys.argv[1], sys.argv[2]
path = Path(".env")
lines = path.read_text(encoding="utf-8").splitlines()
lines = [
    f"PUID={uid}" if line.startswith("PUID=") else
    f"PGID={gid}" if line.startswith("PGID=") else
    line
    for line in lines
]
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
fi

printf '%s\n' "Created a local 32-byte hex JWT secret at .local/secrets/jwt.hex."
printf '%s\n' "Created persistent local data directories under .local/data/."
printf '%s\n' "The secret is not printed. Review .env and replace both image placeholders with verified digests."
printf '%s\n' "No containers were started."

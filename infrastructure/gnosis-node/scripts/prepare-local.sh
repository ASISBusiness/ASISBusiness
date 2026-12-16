#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v openssl >/dev/null 2>&1; then
  printf '%s\n' "ERROR: openssl is required to generate the local Engine API JWT secret." >&2
  exit 1
fi

mkdir -p .local/secrets
chmod 700 .local .local/secrets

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
fi

printf '%s\n' "Created a local 32-byte hex JWT secret at .local/secrets/jwt.hex."
printf '%s\n' "The secret is not printed. Review .env and replace both image placeholders with verified digests."
printf '%s\n' "No containers were started."

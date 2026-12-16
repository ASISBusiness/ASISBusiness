from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
COMPOSE = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
ENV_EXAMPLE = (ROOT / ".env.example").read_text(encoding="utf-8")


class ComposeSafetyContract(unittest.TestCase):
    def test_images_require_digest_references(self):
        self.assertIn("ERIGON_IMAGE:?Set ERIGON_IMAGE", COMPOSE)
        self.assertIn("TEKU_IMAGE:?Set TEKU_IMAGE", COMPOSE)
        self.assertIn("ERIGON_IMAGE=docker.io/erigontech/erigon@sha256:REPLACE_", ENV_EXAMPLE)
        self.assertIn("TEKU_IMAGE=docker.io/consensys/teku@sha256:REPLACE_", ENV_EXAMPLE)

    def test_external_consensus_and_jwt_are_configured(self):
        self.assertIn("--externalcl", COMPOSE)
        self.assertIn("--authrpc.jwtsecret=/run/secrets/jwt_secret", COMPOSE)
        self.assertIn("--ee-jwt-secret-file=/run/secrets/jwt_secret", COMPOSE)
        self.assertIn('file: "${JWT_SECRET_FILE', COMPOSE)

    def test_engine_api_is_not_published(self):
        self.assertIn("--authrpc.port=8551", COMPOSE)
        self.assertNotIn("8551:8551", COMPOSE)
        self.assertIn('"127.0.0.1:8545:8545/tcp"', COMPOSE)

    def test_admin_apis_are_loopback_bound_on_host(self):
        self.assertIn('"127.0.0.1:5051:5051/tcp"', COMPOSE)
        self.assertIn('"127.0.0.1:8545:8545/tcp"', COMPOSE)

    def test_no_validator_service_or_key_mount(self):
        self.assertNotRegex(COMPOSE, r"(?m)^\s{2}validator:")
        self.assertNotIn("validator-keys", COMPOSE)
        self.assertNotIn("keystore", COMPOSE)

    def test_chain_identity_and_external_cl(self):
        self.assertIn("--chain=gnosis", COMPOSE)
        self.assertIn("--network=gnosis", COMPOSE)
        self.assertIn("--externalcl", COMPOSE)

    def test_persistent_data_is_local_and_secret_is_not_in_git(self):
        self.assertIn("./.local/data/erigon:/home/erigon/data", COMPOSE)
        self.assertIn("./.local/data/teku:/data", COMPOSE)
        self.assertNotIn("jwt.hex:", COMPOSE)


if __name__ == "__main__":
    unittest.main()

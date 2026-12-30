import unittest
from datetime import datetime, timedelta, timezone

from asis_rwa.verification import OracleObservation, verify_observation


NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def observation(**overrides):
    values = {
        "asset_id": "ASIS-RWA-001-DEMO",
        "chain_id": 11155111,
        "asset_reference": "0x0000000000000000000000000000000000000001",
        "value": "125000.00",
        "observed_at": NOW - timedelta(seconds=30),
        "source_id": "test-adapter",
        "source_authenticated": True,
        "finalized": True,
    }
    values.update(overrides)
    return OracleObservation(**values)


def verify(item, **overrides):
    args = {
        "expected_asset_id": "ASIS-RWA-001-DEMO",
        "expected_chain_id": 11155111,
        "expected_asset_reference": "0x0000000000000000000000000000000000000001",
        "now": NOW,
        "max_age": timedelta(minutes=5),
    }
    args.update(overrides)
    return verify_observation(item, **args)


class OracleVerificationTests(unittest.TestCase):
    def test_accepts_fresh_authenticated_finalized_observation(self):
        result = verify(observation())
        self.assertTrue(result.accepted)
        self.assertEqual(result.normalized_value, "125000.00")
        self.assertEqual(result.reason_codes, ())

    def test_rejects_unauthenticated_source(self):
        result = verify(observation(source_authenticated=False))
        self.assertFalse(result.accepted)
        self.assertIn("SOURCE_NOT_AUTHENTICATED", result.reason_codes)

    def test_rejects_non_finalized_observation(self):
        result = verify(observation(finalized=False))
        self.assertIn("OBSERVATION_NOT_FINALIZED", result.reason_codes)

    def test_rejects_stale_observation(self):
        result = verify(observation(observed_at=NOW - timedelta(minutes=6)))
        self.assertIn("OBSERVATION_STALE", result.reason_codes)

    def test_rejects_future_observation(self):
        result = verify(observation(observed_at=NOW + timedelta(seconds=1)))
        self.assertIn("OBSERVATION_FROM_FUTURE", result.reason_codes)

    def test_rejects_non_utc_timestamp(self):
        local = datetime(2026, 12, 30, 7, 0)
        result = verify(observation(observed_at=local))
        self.assertIn("TIMESTAMP_NOT_UTC", result.reason_codes)

    def test_rejects_wrong_asset_or_chain(self):
        result = verify(observation(asset_id="OTHER", chain_id=1))
        self.assertIn("ASSET_ID_MISMATCH", result.reason_codes)
        self.assertIn("CHAIN_ID_MISMATCH", result.reason_codes)

    def test_rejects_wrong_asset_reference(self):
        result = verify(observation(asset_reference="unexpected-reference"))
        self.assertIn("ASSET_REFERENCE_MISMATCH", result.reason_codes)

    def test_rejects_zero_negative_nan_and_infinite_values(self):
        for value in ("0", "-1", "NaN", "Infinity"):
            with self.subTest(value=value):
                result = verify(observation(value=value))
                self.assertFalse(result.accepted)
                self.assertIn("INVALID_VALUE", result.reason_codes)

    def test_rejects_malformed_value(self):
        result = verify(observation(value="not-a-number"))
        self.assertIn("INVALID_VALUE", result.reason_codes)

    def test_rejects_missing_source_identity(self):
        result = verify(observation(source_id=" "))
        self.assertIn("MISSING_SOURCE_ID", result.reason_codes)

    def test_rejects_invalid_max_age(self):
        result = verify(observation(), max_age=timedelta(0))
        self.assertIn("INVALID_MAX_AGE", result.reason_codes)

    def test_rejects_non_observation_input(self):
        result = verify_observation(
            None,
            expected_asset_id="ASIS-RWA-001-DEMO",
            expected_chain_id=11155111,
            expected_asset_reference="ref",
            now=NOW,
            max_age=timedelta(minutes=5),
        )
        self.assertEqual(result.reason_codes, ("INVALID_OBSERVATION_TYPE",))


if __name__ == "__main__":
    unittest.main()

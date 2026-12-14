import unittest

from audit.validate_evidence import ManifestError, validate_manifest


def sample_manifest():
    return {
        "manifest_version": 1,
        "project": "test",
        "scope": "bounded test scope",
        "review_period": "2026-01-01/2026-01-31",
        "overall_status": "EVIDENCE_INCOMPLETE",
        "critical_findings_open": True,
        "protocols": {
            name: {
                "status": "NOT_STARTED",
                "controls": [{
                    "control_id": f"TEST-{index}",
                    "description": "test control",
                    "status": "NOT_STARTED",
                    "evidence": [],
                }],
            }
            for index, name in enumerate((
                "governance_authorization",
                "payload_technical_integrity",
                "execution_observed_state",
                "independent_closeout_resilience",
            ))
        },
    }


class EvidenceManifestTests(unittest.TestCase):
    def test_incomplete_manifest_is_structurally_valid(self):
        self.assertEqual(validate_manifest(sample_manifest()), [])

    def test_missing_protocol_fails_closed(self):
        manifest = sample_manifest()
        del manifest["protocols"]["execution_observed_state"]
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_verified_control_requires_evidence(self):
        manifest = sample_manifest()
        control = manifest["protocols"]["governance_authorization"]["controls"][0]
        control["status"] = "VERIFIED"
        self.assertTrue(validate_manifest(manifest))

    def test_overall_verified_with_open_critical_finding_is_rejected(self):
        manifest = sample_manifest()
        manifest["overall_status"] = "VERIFIED"
        self.assertTrue(validate_manifest(manifest))


if __name__ == "__main__":
    unittest.main()

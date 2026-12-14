import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from audit.validate_evidence import (
    PROTOCOL_CONTROL_REGISTER,
    ManifestError,
    main,
    validate_manifest,
)


def sample_manifest(verified=False):
    protocols = {}
    for protocol_name, controls in PROTOCOL_CONTROL_REGISTER.items():
        entries = []
        for control_id, description in controls.items():
            evidence = []
            if verified:
                evidence = [{
                    "evidence_id": f"EVID-{control_id}",
                    "description": "Test fixture only; not external evidence",
                    "scope": "Unit-test fixture",
                    "source_ref": "fixture://not-authenticated",
                    "artifact_type": "system_record",
                    "observed_at_utc": "2020-01-01T09:00:00Z",
                    "reviewer": "test-reviewer",
                    "reviewed_at_utc": "2020-01-01T09:05:00Z",
                }]
            entries.append({
                "control_id": control_id,
                "description": description,
                "status": "VERIFIED" if verified else "NOT_STARTED",
                "evidence": evidence,
            })
        protocols[protocol_name] = {
            "status": "VERIFIED" if verified else "NOT_STARTED",
            "controls": entries,
        }
    return {
        "manifest_version": 1,
        "project": "test",
        "scope": "bounded unit-test fixture",
        "review_period": "2020-01-01/2020-01-02",
        "overall_status": "VERIFIED" if verified else "BLOCKED",
        "critical_findings_open": not verified,
        "protocols": protocols,
    }


class EvidenceManifestTests(unittest.TestCase):
    def test_incomplete_manifest_is_structurally_valid(self):
        self.assertEqual(validate_manifest(sample_manifest()), [])

    def test_strict_mode_rejects_incomplete_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(sample_manifest()), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["validate_evidence.py", "--require-verified", str(path)]), 1)

    def test_complete_declared_manifest_passes_strict_mode(self):
        manifest = sample_manifest(verified=True)
        self.assertEqual(validate_manifest(manifest), [])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["validate_evidence.py", "--require-verified", str(path)]), 0)

    def test_missing_required_control_fails(self):
        manifest = sample_manifest()
        manifest["protocols"]["execution_observed_state"]["controls"].pop()
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_duplicate_control_id_fails(self):
        manifest = sample_manifest()
        controls = manifest["protocols"]["governance_authorization"]["controls"]
        controls[1]["control_id"] = controls[0]["control_id"]
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_duplicate_evidence_id_fails(self):
        manifest = sample_manifest(verified=True)
        controls = manifest["protocols"]["governance_authorization"]["controls"]
        controls[1]["evidence"][0]["evidence_id"] = controls[0]["evidence"][0]["evidence_id"]
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_boolean_manifest_version_is_rejected(self):
        manifest = sample_manifest()
        manifest["manifest_version"] = True
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_unknown_fields_are_rejected(self):
        manifest = sample_manifest()
        manifest["unexpected"] = "not allowed"
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_duplicate_json_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text('{"manifest_version": 1, "manifest_version": 1}', encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["validate_evidence.py", str(path)]), 1)

    def test_impossible_calendar_timestamp_is_rejected(self):
        manifest = sample_manifest(verified=True)
        item = manifest["protocols"]["governance_authorization"]["controls"][0]["evidence"][0]
        item["observed_at_utc"] = "2026-99-99T99:99:99Z"
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_review_cannot_precede_observation(self):
        manifest = sample_manifest(verified=True)
        item = manifest["protocols"]["governance_authorization"]["controls"][0]["evidence"][0]
        item["observed_at_utc"] = "2020-01-01T09:10:00Z"
        item["reviewed_at_utc"] = "2020-01-01T09:05:00Z"
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_file_evidence_requires_sha256(self):
        manifest = sample_manifest(verified=True)
        item = manifest["protocols"]["governance_authorization"]["controls"][0]["evidence"][0]
        item["artifact_type"] = "file"
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_non_file_evidence_does_not_require_sha256(self):
        manifest = sample_manifest(verified=True)
        self.assertEqual(validate_manifest(manifest), [])

    def test_verified_evidence_requires_reviewer_metadata(self):
        manifest = sample_manifest(verified=True)
        item = manifest["protocols"]["governance_authorization"]["controls"][0]["evidence"][0]
        del item["reviewer"]
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_protocol_status_must_match_control_statuses(self):
        manifest = sample_manifest()
        manifest["protocols"]["governance_authorization"]["controls"][0]["status"] = "IN_PROGRESS"
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_overall_status_must_match_protocols_and_critical_findings(self):
        manifest = sample_manifest()
        manifest["overall_status"] = "EVIDENCE_INCOMPLETE"
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_json_output_is_machine_readable_and_disclaims_authentication(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(sample_manifest()), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["validate_evidence.py", "--json", str(path)]), 0)
            result = json.loads(output.getvalue())
            self.assertTrue(result["structural_valid"])
            self.assertFalse(result["manifest_acceptance_declared"])
            self.assertFalse(result["evidence_authenticated"])

    def test_usage_error_returns_two(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["validate_evidence.py"]), 2)


if __name__ == "__main__":
    unittest.main()

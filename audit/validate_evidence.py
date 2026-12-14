#!/usr/bin/env python3
"""Validate evidence-manifest structure; never verifies external facts."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

STATUSES = {
    "NOT_STARTED",
    "IN_PROGRESS",
    "EVIDENCE_INCOMPLETE",
    "BLOCKED",
    "VERIFIED",
}
PROTOCOLS = (
    "governance_authorization",
    "payload_technical_integrity",
    "execution_observed_state",
    "independent_closeout_resilience",
)
REQUIRED_EVIDENCE_FIELDS = {
    "evidence_id",
    "description",
    "source_ref",
    "sha256",
    "observed_at_utc",
    "reviewer",
    "reviewed_at_utc",
}
SHA256 = re.compile(r"^[a-f0-9]{64}$")
UTC_TIMESTAMP = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$"
)


class ManifestError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ManifestError(message)


def validate_manifest(data: object) -> list[str]:
    require(isinstance(data, dict), "manifest must be a JSON object")
    assert isinstance(data, dict)
    require(data.get("manifest_version") == 1, "manifest_version must equal 1")
    for field in ("project", "scope", "review_period"):
        require(isinstance(data.get(field), str) and data[field].strip(),
                f"{field} must be a non-empty string")
    require(isinstance(data.get("overall_status"), str) and data["overall_status"] in STATUSES,
            "overall_status is missing or invalid")
    require(isinstance(data.get("critical_findings_open"), bool),
            "critical_findings_open must be a JSON boolean")

    protocols = data.get("protocols")
    require(isinstance(protocols, dict), "protocols must be an object")
    assert isinstance(protocols, dict)
    errors: list[str] = []

    for protocol_name in PROTOCOLS:
        protocol = protocols.get(protocol_name)
        require(isinstance(protocol, dict),
                f"missing protocol: {protocol_name}")
        assert isinstance(protocol, dict)
        require(isinstance(protocol.get("status"), str) and protocol["status"] in STATUSES,
                f"{protocol_name}: invalid status")
        controls = protocol.get("controls")
        require(isinstance(controls, list) and controls,
                f"{protocol_name}: controls must be a non-empty array")

        for index, control in enumerate(controls):
            prefix = f"{protocol_name}.controls[{index}]"
            require(isinstance(control, dict), f"{prefix}: must be an object")
            assert isinstance(control, dict)
            for field in ("control_id", "description"):
                require(isinstance(control.get(field), str) and control[field].strip(),
                        f"{prefix}: {field} must be non-empty")
            status = control.get("status")
            require(isinstance(status, str) and status in STATUSES, f"{prefix}: invalid status")
            evidence = control.get("evidence")
            require(isinstance(evidence, list), f"{prefix}: evidence must be an array")

            for e_index, item in enumerate(evidence):
                e_prefix = f"{prefix}.evidence[{e_index}]"
                require(isinstance(item, dict), f"{e_prefix}: must be an object")
                assert isinstance(item, dict)
                missing = REQUIRED_EVIDENCE_FIELDS - item.keys()
                require(not missing,
                        f"{e_prefix}: missing fields: {', '.join(sorted(missing))}")
                for field in REQUIRED_EVIDENCE_FIELDS:
                    require(isinstance(item[field], str) and item[field].strip(),
                            f"{e_prefix}: {field} must be a non-empty string")
                require(SHA256.fullmatch(item["sha256"]) is not None,
                        f"{e_prefix}: sha256 must be 64 lowercase hex characters")
                require(UTC_TIMESTAMP.fullmatch(item["observed_at_utc"]) is not None,
                        f"{e_prefix}: observed_at_utc must be UTC ISO-8601")
                require(UTC_TIMESTAMP.fullmatch(item["reviewed_at_utc"]) is not None,
                        f"{e_prefix}: reviewed_at_utc must be UTC ISO-8601")

            if status == "VERIFIED" and not evidence:
                errors.append(f"{prefix}: VERIFIED requires at least one evidence item")

        if protocol["status"] == "VERIFIED":
            if any(c.get("status") != "VERIFIED" for c in controls):
                errors.append(f"{protocol_name}: protocol VERIFIED but a control is not VERIFIED")

    if data["overall_status"] == "VERIFIED":
        if data["critical_findings_open"]:
            errors.append("overall_status VERIFIED while critical_findings_open is true")
        if any(protocols[p].get("status") != "VERIFIED" for p in PROTOCOLS):
            errors.append("overall_status VERIFIED while one or more protocols are not VERIFIED")

    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"Usage: {Path(argv[0]).name} MANIFEST.json", file=sys.stderr)
        return 2
    path = Path(argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        errors = validate_manifest(data)
    except (OSError, json.JSONDecodeError, ManifestError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1

    if errors:
        for error in errors:
            print(f"INVALID: {error}", file=sys.stderr)
        return 1

    print("STRUCTURE_VALID: manifest fields and status consistency checks passed.")
    print("EVIDENCE_NOT_AUTHENTICATED: external evidence and reviewer conclusions were not independently verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

#!/usr/bin/env python3
"""Validate assurance-manifest structure and declared gate status.

This tool does not retrieve, authenticate, or independently verify external evidence.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATUSES = {
    "NOT_STARTED",
    "IN_PROGRESS",
    "EVIDENCE_INCOMPLETE",
    "BLOCKED",
    "VERIFIED",
}
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
UTC_TIMESTAMP = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$"
)
SHA256 = re.compile(r"^[a-f0-9]{64}$")

PROTOCOL_CONTROL_REGISTER = {
    "governance_authorization": {
        "GOV-001": "Privileged role and permission inventory",
        "GOV-002": "Temporary grant, revocation, and retained-role disposition",
        "GOV-003": "Authorization exceptions, owner, and independent review",
    },
    "payload_technical_integrity": {
        "TECH-001": "Exact source commit and immutable payload digest",
        "TECH-002": "Network, contract, selector, parameter, ordering, and dependency validation",
        "TECH-003": "Reproducible static checks and simulation disposition",
    },
    "execution_observed_state": {
        "EXEC-001": "Authorized execution reference, receipt, block identity, and finality",
        "EXEC-002": "Independent post-execution state reads",
        "EXEC-003": "Expected-versus-observed reconciliation and exception disposition",
    },
    "independent_closeout_resilience": {
        "CLOSE-001": "In-scope resource inventory and exception reconciliation",
        "CLOSE-002": "Recovery, withdrawal, rollback, and continuity-path review",
        "CLOSE-003": "Monitoring ownership, escalation path, and review cadence",
        "CLOSE-004": "Distribution and claims logic review before activation",
    },
}
PROTOCOLS = tuple(PROTOCOL_CONTROL_REGISTER)
TOP_LEVEL_FIELDS = {
    "manifest_version",
    "project",
    "scope",
    "review_period",
    "overall_status",
    "critical_findings_open",
    "protocols",
}
EVIDENCE_REQUIRED_FIELDS = {
    "evidence_id",
    "description",
    "scope",
    "source_ref",
    "artifact_type",
    "observed_at_utc",
}
EVIDENCE_OPTIONAL_FIELDS = {
    "sha256",
    "reviewer",
    "reviewed_at_utc",
}
ARTIFACT_TYPES = {"file", "system_record", "controlled_reference"}


class ManifestError(ValueError):
    """Raised when the manifest cannot be safely interpreted."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ManifestError(message)


def reject_unknown_fields(value: dict[str, Any], allowed: set[str], context: str) -> None:
    unknown = set(value) - allowed
    require(not unknown, f"{context}: unsupported fields: {', '.join(sorted(unknown))}")


def reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ManifestError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_utc_timestamp(value: object, context: str, now_utc: datetime) -> datetime:
    require(isinstance(value, str) and UTC_TIMESTAMP.fullmatch(value) is not None,
            f"{context}: timestamp must be UTC ISO-8601 ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise ManifestError(f"{context}: invalid calendar timestamp") from exc
    require(parsed <= now_utc, f"{context}: timestamp must not be in the future")
    return parsed


def aggregate_status(statuses: list[str]) -> str:
    if statuses and all(status == "VERIFIED" for status in statuses):
        return "VERIFIED"
    for candidate in ("BLOCKED", "EVIDENCE_INCOMPLETE", "IN_PROGRESS"):
        if candidate in statuses:
            return candidate
    return "NOT_STARTED"


def validate_manifest(
    data: object, *, now_utc: datetime | None = None
) -> list[str]:
    require(isinstance(data, dict), "manifest must be a JSON object")
    reject_unknown_fields(data, TOP_LEVEL_FIELDS, "manifest")
    require(type(data.get("manifest_version")) is int and data["manifest_version"] == 1,
            "manifest_version must be the integer 1")
    for field in ("project", "scope", "review_period"):
        require(isinstance(data.get(field), str) and data[field].strip(),
                f"{field} must be a non-empty string")
    require(isinstance(data.get("overall_status"), str)
            and data["overall_status"] in STATUSES,
            "overall_status is missing or invalid")
    require(type(data.get("critical_findings_open")) is bool,
            "critical_findings_open must be a JSON boolean")

    if now_utc is None:
        now_utc = datetime.now(timezone.utc)
    require(now_utc.tzinfo is not None and now_utc.utcoffset() == timezone.utc.utcoffset(now_utc),
            "now_utc must be timezone-aware UTC")

    protocols = data.get("protocols")
    require(isinstance(protocols, dict), "protocols must be an object")
    reject_unknown_fields(protocols, set(PROTOCOLS), "protocols")
    require(set(protocols) == set(PROTOCOLS),
            "protocols must contain exactly the four required protocol sections")

    errors: list[str] = []
    protocol_statuses: list[str] = []
    seen_evidence_ids: set[str] = set()

    for protocol_name, required_controls in PROTOCOL_CONTROL_REGISTER.items():
        protocol = protocols[protocol_name]
        prefix = protocol_name
        require(isinstance(protocol, dict), f"{prefix}: must be an object")
        reject_unknown_fields(protocol, {"status", "controls"}, prefix)
        status = protocol.get("status")
        require(isinstance(status, str) and status in STATUSES,
                f"{prefix}: invalid status")
        controls = protocol.get("controls")
        require(isinstance(controls, list), f"{prefix}: controls must be an array")

        seen_control_ids: set[str] = set()
        control_statuses: list[str] = []
        for index, control in enumerate(controls):
            control_prefix = f"{prefix}.controls[{index}]"
            require(isinstance(control, dict), f"{control_prefix}: must be an object")
            reject_unknown_fields(control, {"control_id", "description", "status", "evidence"},
                                  control_prefix)
            control_id = control.get("control_id")
            require(isinstance(control_id, str) and control_id.strip(),
                    f"{control_prefix}: control_id must be non-empty")
            require(control_id not in seen_control_ids,
                    f"{control_prefix}: duplicate control_id {control_id}")
            seen_control_ids.add(control_id)
            require(control_id in required_controls,
                    f"{control_prefix}: control_id is not in the required control register")
            require(control.get("description") == required_controls[control_id],
                    f"{control_prefix}: description does not match the required control register")
            control_status = control.get("status")
            require(isinstance(control_status, str) and control_status in STATUSES,
                    f"{control_prefix}: invalid status")
            control_statuses.append(control_status)

            evidence = control.get("evidence")
            require(isinstance(evidence, list), f"{control_prefix}: evidence must be an array")
            if control_status == "VERIFIED" and not evidence:
                errors.append(f"{control_prefix}: VERIFIED requires at least one evidence item")

            for evidence_index, item in enumerate(evidence):
                evidence_prefix = f"{control_prefix}.evidence[{evidence_index}]"
                require(isinstance(item, dict), f"{evidence_prefix}: must be an object")
                reject_unknown_fields(
                    item,
                    EVIDENCE_REQUIRED_FIELDS | EVIDENCE_OPTIONAL_FIELDS,
                    evidence_prefix,
                )
                missing = EVIDENCE_REQUIRED_FIELDS - item.keys()
                require(not missing,
                        f"{evidence_prefix}: missing fields: {', '.join(sorted(missing))}")
                for field in EVIDENCE_REQUIRED_FIELDS:
                    require(isinstance(item[field], str) and item[field].strip(),
                            f"{evidence_prefix}: {field} must be a non-empty string")
                evidence_id = item["evidence_id"]
                require(evidence_id not in seen_evidence_ids,
                        f"{evidence_prefix}: duplicate evidence_id {evidence_id}")
                seen_evidence_ids.add(evidence_id)

                artifact_type = item["artifact_type"]
                require(isinstance(artifact_type, str) and artifact_type in ARTIFACT_TYPES,
                        f"{evidence_prefix}: unsupported artifact_type")
                sha256 = item.get("sha256")
                if artifact_type == "file":
                    require(isinstance(sha256, str) and SHA256.fullmatch(sha256) is not None,
                            f"{evidence_prefix}: file evidence requires a 64-character lowercase SHA-256")
                elif sha256 is not None:
                    require(isinstance(sha256, str) and SHA256.fullmatch(sha256) is not None,
                            f"{evidence_prefix}: sha256 must be 64 lowercase hex characters")

                observed_at = parse_utc_timestamp(
                    item["observed_at_utc"], f"{evidence_prefix}.observed_at_utc", now_utc
                )
                reviewer = item.get("reviewer")
                reviewed_at_value = item.get("reviewed_at_utc")
                has_reviewer = isinstance(reviewer, str) and bool(reviewer.strip())
                has_reviewed_at = isinstance(reviewed_at_value, str) and bool(reviewed_at_value.strip())
                require((reviewer is None and reviewed_at_value is None)
                        or (has_reviewer and has_reviewed_at),
                        f"{evidence_prefix}: reviewer and reviewed_at_utc must be supplied together")
                if control_status == "VERIFIED":
                    require(has_reviewer and has_reviewed_at,
                            f"{evidence_prefix}: VERIFIED evidence requires reviewer and reviewed_at_utc")
                if has_reviewed_at:
                    reviewed_at = parse_utc_timestamp(
                        reviewed_at_value, f"{evidence_prefix}.reviewed_at_utc", now_utc
                    )
                    require(observed_at <= reviewed_at,
                            f"{evidence_prefix}: observed_at_utc must not be after reviewed_at_utc")

        missing_controls = set(required_controls) - seen_control_ids
        require(not missing_controls,
                f"{prefix}: missing required controls: {', '.join(sorted(missing_controls))}")
        expected_protocol_status = aggregate_status(control_statuses)
        require(status == expected_protocol_status,
                f"{prefix}: status must be {expected_protocol_status} for its control statuses")
        protocol_statuses.append(status)

    expected_overall_status = (
        "BLOCKED" if data["critical_findings_open"]
        else aggregate_status(protocol_statuses)
    )
    require(data["overall_status"] == expected_overall_status,
            f"overall_status must be {expected_overall_status} for protocol statuses and critical findings")

    return errors


def manifest_acceptance_declared(data: dict[str, Any], errors: list[str]) -> bool:
    if errors or data.get("overall_status") != "VERIFIED":
        return False
    if data.get("critical_findings_open") is not False:
        return False
    for protocol in data["protocols"].values():
        if protocol.get("status") != "VERIFIED":
            return False
        if any(control.get("status") != "VERIFIED" for control in protocol["controls"]):
            return False
    return True


def main(argv: list[str]) -> int:
    args = argv[1:]
    require_verified = "--require-verified" in args
    json_output = "--json" in args
    positional = [arg for arg in args if not arg.startswith("--")]
    unknown_options = [arg for arg in args if arg.startswith("--")
                       and arg not in {"--require-verified", "--json"}]
    if unknown_options or len(positional) != 1:
        print(
            f"Usage: {Path(argv[0]).name} [--require-verified] [--json] MANIFEST.json",
            file=sys.stderr,
        )
        return 2

    path = Path(positional[0])
    try:
        require(path.stat().st_size <= MAX_MANIFEST_BYTES,
                f"manifest exceeds {MAX_MANIFEST_BYTES} byte limit")
        data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_json_keys,
        )
        errors = validate_manifest(data)
    except (OSError, UnicodeError, json.JSONDecodeError, ManifestError) as exc:
        if json_output:
            print(json.dumps({
                "structural_valid": False,
                "manifest_acceptance_declared": False,
                "evidence_authenticated": False,
                "errors": [str(exc)],
            }, sort_keys=True))
        else:
            print(f"INVALID: {exc}", file=sys.stderr)
        return 1

    accepted = manifest_acceptance_declared(data, errors)
    if json_output:
        print(json.dumps({
            "structural_valid": True,
            "manifest_consistent": not errors,
            "manifest_acceptance_declared": accepted,
            "evidence_authenticated": False,
            "errors": errors,
        }, sort_keys=True))
    elif errors:
        print("MANIFEST_INCONSISTENT", file=sys.stderr)
        for error in errors:
            print(f"INVALID: {error}", file=sys.stderr)
        print("EVIDENCE_NOT_AUTHENTICATED", file=sys.stderr)
        return 1
    else:
        print("STRUCTURE_VALID: manifest structure and consistency checks passed.")
        print("EVIDENCE_NOT_AUTHENTICATED: external evidence and reviewer independence were not independently verified.")
        print("MANIFEST_ACCEPTANCE_DECLARED" if accepted else "ASSURANCE_NOT_ACCEPTED")

    if errors:
        return 1
    if require_verified and not accepted:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

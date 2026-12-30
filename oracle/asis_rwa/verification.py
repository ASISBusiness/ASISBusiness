"""Fail-closed validation for externally supplied RWA oracle observations.

The caller must set source_authenticated only after a separately reviewed adapter
has authenticated the provider response. This module does not verify signatures,
query a blockchain, or establish that an asset or reserve exists.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional


@dataclass(frozen=True)
class OracleObservation:
    asset_id: str
    chain_id: int
    asset_reference: str
    value: str
    observed_at: datetime
    source_id: str
    source_authenticated: bool
    finalized: bool


@dataclass(frozen=True)
class VerificationResult:
    accepted: bool
    reason_codes: tuple[str, ...]
    normalized_value: Optional[str] = None


def verify_observation(
    observation: OracleObservation,
    *,
    expected_asset_id: str,
    expected_chain_id: int,
    expected_asset_reference: str,
    now: datetime,
    max_age: timedelta,
) -> VerificationResult:
    """Validate an adapter-authenticated observation; reject on any ambiguity."""
    reasons: list[str] = []

    if not isinstance(observation, OracleObservation):
        return VerificationResult(False, ("INVALID_OBSERVATION_TYPE",))
    if not expected_asset_id or observation.asset_id != expected_asset_id:
        reasons.append("ASSET_ID_MISMATCH")
    if type(observation.chain_id) is not int or observation.chain_id <= 0:
        reasons.append("INVALID_CHAIN_ID")
    elif observation.chain_id != expected_chain_id:
        reasons.append("CHAIN_ID_MISMATCH")
    if not expected_asset_reference or observation.asset_reference != expected_asset_reference:
        reasons.append("ASSET_REFERENCE_MISMATCH")
    if not isinstance(observation.source_id, str) or not observation.source_id.strip():
        reasons.append("MISSING_SOURCE_ID")
    if observation.source_authenticated is not True:
        reasons.append("SOURCE_NOT_AUTHENTICATED")
    if observation.finalized is not True:
        reasons.append("OBSERVATION_NOT_FINALIZED")

    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() != timedelta(0):
        reasons.append("INVALID_VERIFIER_CLOCK")
    if not isinstance(observation.observed_at, datetime):
        reasons.append("INVALID_OBSERVATION_TIMESTAMP")
    elif observation.observed_at.tzinfo is None or observation.observed_at.utcoffset() != timedelta(0):
        reasons.append("TIMESTAMP_NOT_UTC")
    elif isinstance(now, datetime) and now.tzinfo is not None:
        if observation.observed_at > now:
            reasons.append("OBSERVATION_FROM_FUTURE")
        elif not isinstance(max_age, timedelta) or max_age <= timedelta(0):
            reasons.append("INVALID_MAX_AGE")
        elif now - observation.observed_at > max_age:
            reasons.append("OBSERVATION_STALE")

    normalized_value: Optional[str] = None
    try:
        parsed = Decimal(observation.value)
        if not parsed.is_finite() or parsed <= 0:
            reasons.append("INVALID_VALUE")
        else:
            normalized_value = format(parsed, "f")
    except (InvalidOperation, TypeError, ValueError):
        reasons.append("INVALID_VALUE")

    return VerificationResult(
        accepted=not reasons,
        reason_codes=tuple(sorted(set(reasons))),
        normalized_value=normalized_value if not reasons else None,
    )

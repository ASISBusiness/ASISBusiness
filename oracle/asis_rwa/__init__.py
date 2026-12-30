"""ASIS-RWA-001 oracle verification primitives.

No network clients, signing, transaction submission, or custody operations.
"""
from .verification import OracleObservation, VerificationResult, verify_observation

__all__ = ["OracleObservation", "VerificationResult", "verify_observation"]

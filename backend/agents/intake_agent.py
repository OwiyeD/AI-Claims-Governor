"""Intake Agent (doc Section 7.2): receives the claim submission, validates
completeness, and triggers downstream processing.
"""

from datetime import datetime, timezone

from backend.models import ClaimIntake


class IntakeValidationError(Exception):
    pass


def process_intake(raw: dict) -> ClaimIntake:
    """Validate a raw claim payload against the intake schema.

    Pydantic enforces field presence/types (doc's 'validates completeness');
    a ValidationError here means the claim is incomplete or malformed and
    should be rejected before any downstream agent runs.
    """
    try:
        claim = ClaimIntake(**raw)
    except Exception as exc:  # pydantic.ValidationError
        raise IntakeValidationError(str(exc)) from exc

    if not claim.submitted_at:
        claim.submitted_at = datetime.now(timezone.utc).isoformat()

    return claim

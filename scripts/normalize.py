"""Prepare only canonical, validated tailored data for both PDF templates."""

from schema import MasterResume, TailoredResume, validate_against_profile


def normalize_resume(data: dict, profile: MasterResume | None = None) -> dict:
    """Reject incompatible section shapes and never infer dates from missing data."""
    tailored = TailoredResume.model_validate(data)
    if profile is not None:
        validate_against_profile(tailored, profile)
    return tailored.model_dump(mode="json", exclude_none=True)

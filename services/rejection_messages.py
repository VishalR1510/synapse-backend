# Internal rejection reason codes mapped to user-facing messages.
# The codes themselves are NEVER exposed in API responses.

REJECTION_MESSAGES = {
    "hazardous_classification": (
        "Only non-hazardous waste is accepted on this platform. "
        "Please review your hazard classification before resubmitting."
    ),
    "pH_out_of_range": (
        "The pH value you submitted falls outside the acceptable range. "
        "Please verify this against your lab report and resubmit."
    ),
    "moisture_too_high": (
        "Moisture content exceeds the acceptable limit. "
        "Please review your sample data or consider pre-treatment."
    ),
    "missing_lab_report": (
        "A certified lab report is required to complete verification. "
        "Please upload a valid report and resubmit."
    ),
    "lab_report_inconsistency": (
        "The values in your submitted data appear inconsistent with your lab report. "
        "Please review both and resubmit."
    ),
}


def get_rejection_message(code: str) -> str:
    """Return user-facing message for an internal rejection code."""
    return REJECTION_MESSAGES.get(
        code,
        "Verification could not be completed. Please contact support.",
    )

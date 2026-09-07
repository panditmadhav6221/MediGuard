RISK_LOW = "LOW"
RISK_MEDIUM = "MEDIUM"
RISK_HIGH = "HIGH"


def categorize_risk(status: str, failed_checks: list[str], prescription_inactive: bool = False) -> str:
    if status == "PASS":
        return RISK_LOW

    if {"patient_valid", "medicine_valid", "not_expired"} & set(failed_checks):
        return RISK_HIGH

    if "prescription_match" in failed_checks and not prescription_inactive:
        return RISK_HIGH

    if "prescription_match" in failed_checks and prescription_inactive:
        return RISK_MEDIUM

    if "dose_match" in failed_checks:
        return RISK_MEDIUM

    return RISK_LOW


def get_recommended_action(status: str, risk_level: str, failed_checks: list[str], prescription_inactive: bool = False) -> str:
    if status == "PASS":
        return "Proceed with medication administration."

    if "patient_valid" in failed_checks:
        return "STOP: Patient identity could not be verified. Do NOT administer."

    if "medicine_valid" in failed_checks:
        return "STOP: Medicine could not be verified. Do NOT administer."

    if "not_expired" in failed_checks:
        return "STOP: Drug has expired. Quarantine and report to pharmacy."

    if "prescription_match" in failed_checks:
        if prescription_inactive:
            return "STOP: Prescription is no longer active. Contact the prescriber before administering."
        return "STOP: No prescription exists for this medicine. Verify with prescriber."

    if "dose_match" in failed_checks:
        return "CAUTION: Dose mismatch detected. Verify dose with prescription before proceeding."

    return "Review verification details."
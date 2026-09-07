from datetime import date
from db.supabase_client import supabase
from models.schemas import (
    VerifyMedicationRequest,
    VerifyMedicationResponse,
    CheckResult,
    VerificationChecks,
    VerificationLogCreate,
    AlertCreate,
)
from services.risk_engine import categorize_risk, get_recommended_action


def _check_patient(patient_code: str) -> tuple[bool, str, dict | None]:
    result = (
        supabase.table("patients")
        .select("*")
        .eq("patient_code", patient_code)
        .limit(1)
        .execute()
    )
    rows = result.data if result.data else []
    if not rows:
        return False, f"Patient with code '{patient_code}' not found.", None
    patient = rows[0]
    return True, f"{patient['name']} ({patient['patient_code']})", patient


def _check_medicine(medicine_code: str) -> tuple[bool, str, dict | None]:
    result = (
        supabase.table("medicines")
        .select("*")
        .eq("medicine_code", medicine_code)
        .limit(1)
        .execute()
    )
    rows = result.data if result.data else []
    if not rows:
        return False, f"Medicine with code '{medicine_code}' not found.", None
    medicine = rows[0]
    return True, f"{medicine['name']} {medicine['strength']}", medicine


def _check_expiry(medicine: dict) -> tuple[bool, str]:
    expiry_str = medicine["expiry_date"]
    if isinstance(expiry_str, str):
        expiry_date = date.fromisoformat(expiry_str)
    else:
        expiry_date = expiry_str
    today = date.today()
    if expiry_date < today:
        return False, f"Expired on {expiry_str}"
    return True, f"Valid until {expiry_str}"


def _check_prescription(patient_id: str, medicine_id: str) -> tuple[bool, str, dict | None]:
    result = (
        supabase.table("prescriptions")
        .select("*")
        .eq("patient_id", patient_id)
        .eq("medicine_id", medicine_id)
        .limit(10)
        .execute()
    )
    rows = result.data if result.data else []
    active = [r for r in rows if r.get("status") == "ACTIVE"]
    if active:
        return True, "Active prescription verified.", active[0]
    if rows:
        status = rows[0].get("status", "UNKNOWN")
        return False, f"Prescription exists but is {status}.", rows[0]
    return False, "No prescription found for this patient-medicine pair.", None


def _check_dose(prescribed_dose: str, dose_given: str) -> tuple[bool, str]:
    prescribed = prescribed_dose.strip().lower()
    given = dose_given.strip().lower()
    if prescribed == given:
        return True, f"Prescribed: {prescribed_dose} | Scanned: {dose_given}"
    return False, f"Prescribed: {prescribed_dose} | Scanned: {dose_given} - MISMATCH"


def _log_verification(log_data: VerificationLogCreate) -> str:
    result = (
        supabase.table("verification_logs")
        .insert(log_data.model_dump(mode="json"))
        .execute()
    )
    rows = result.data if result.data else []
    return rows[0]["id"] if rows else ""


def _create_alert(alert_data: AlertCreate):
    supabase.table("alerts").insert(alert_data.model_dump()).execute()


def _create_administration_record(prescription_id: str, verification_log_id: str, administered_by: str, dose: str):
    supabase.table("administration_records").insert({
        "prescription_id": prescription_id,
        "verification_log_id": verification_log_id,
        "administered_by": administered_by if administered_by else None,
        "dose_given": dose,
    }).execute()


def verify_medication(req: VerifyMedicationRequest) -> VerifyMedicationResponse:
    failed_checks = []

    patient_passed, patient_msg, patient_record = _check_patient(req.patient_code)
    patient_result = CheckResult(passed=patient_passed, message=patient_msg)
    if not patient_passed:
        failed_checks.append("patient_valid")

    medicine_passed, medicine_msg, medicine_record = _check_medicine(req.medicine_code)
    medicine_result = CheckResult(passed=medicine_passed, message=medicine_msg)
    if not medicine_passed:
        failed_checks.append("medicine_valid")

    expired_passed, expired_msg = False, "Cannot check expiry - medicine not found."
    if medicine_record:
        expired_passed, expired_msg = _check_expiry(medicine_record)
        if not expired_passed:
            failed_checks.append("not_expired")
    expiry_result = CheckResult(passed=expired_passed, message=expired_msg)

    prescription_passed, prescription_msg, prescription_record = False, "Cannot check prescription.", None
    if patient_record and medicine_record:
        prescription_passed, prescription_msg, prescription_record = _check_prescription(
            patient_record["id"], medicine_record["id"]
        )
        if not prescription_passed:
            failed_checks.append("prescription_match")
    prescription_result = CheckResult(passed=prescription_passed, message=prescription_msg)

    dose_passed, dose_msg = True, "Not applicable - no active prescription."
    if prescription_record and prescription_record.get("status") == "ACTIVE":
        dose_passed, dose_msg = _check_dose(prescription_record["dosage"], req.dose_given)
        if not dose_passed:
            failed_checks.append("dose_match")
    dose_result = CheckResult(passed=dose_passed, message=dose_msg)

    checks = VerificationChecks(
        patient_valid=patient_result,
        medicine_valid=medicine_result,
        not_expired=expiry_result,
        prescription_match=prescription_result,
        dose_match=dose_result,
    )

    prescription_inactive = (
        "prescription_match" in failed_checks
        and "patient_valid" not in failed_checks
        and "medicine_valid" not in failed_checks
        and prescription_record is not None
        and prescription_record.get("status") != "ACTIVE"
    )

    if not failed_checks:
        status = "PASS"
    elif {"patient_valid", "medicine_valid"} & set(failed_checks):
        status = "MISMATCH"
    elif "prescription_match" in failed_checks and not prescription_inactive:
        status = "MISMATCH"
    else:
        status = "ALERT"

    risk_level = categorize_risk(status, failed_checks, prescription_inactive)
    recommended_action = get_recommended_action(status, risk_level, failed_checks, prescription_inactive)

    if status == "PASS":
        reason = "All safety checks verified. Safe to administer."
    elif status == "MISMATCH":
        if {"patient_valid", "medicine_valid"} & set(failed_checks):
            reason = "Critical verification failure. Patient or medicine could not be confirmed."
        else:
            reason = "No active prescription found for this medicine. Verify with prescriber."
    elif prescription_inactive:
        reason = "Prescription is no longer active for this medicine."
    else:
        reason = f"Alert triggered. Failed checks: {', '.join(failed_checks)}."

    log_id = _log_verification(VerificationLogCreate(
        patient_id=patient_record["id"] if patient_record else None,
        medicine_id=medicine_record["id"] if medicine_record else None,
        prescription_id=prescription_record["id"] if prescription_record else None,
        performed_by=req.administered_by or None,
        status=status,
        risk_level=risk_level,
        reason=reason,
        checks_json=checks.model_dump(mode="json"),
    ))

    if status != "PASS":
        alert_types = []

        if "patient_valid" in failed_checks:
            alert_types.append("SCAN_ERROR")
        if "medicine_valid" in failed_checks:
            alert_types.append("SCAN_ERROR")
        if "not_expired" in failed_checks:
            alert_types.append("EXPIRED_DRUG")
        if "prescription_match" in failed_checks:
            if prescription_inactive:
                alert_types.append("INACTIVE_PRESCRIPTION")
            else:
                alert_types.append("WRONG_MEDICINE")
        if "dose_match" in failed_checks:
            alert_types.append("DOSE_MISMATCH")

        for at in set(alert_types):
            _create_alert(AlertCreate(
                verification_log_id=log_id or None,
                alert_type=at,
                risk_level=risk_level,
                reason=reason,
                recommended_action=recommended_action,
            ))

    if status == "PASS" and patient_record and medicine_record and prescription_record:
        _create_administration_record(
            prescription_record["id"],
            log_id,
            req.administered_by,
            req.dose_given,
        )

    return VerifyMedicationResponse(
        status=status,
        risk_level=risk_level,
        reason=reason,
        recommended_action=recommended_action,
        checks=checks,
    )

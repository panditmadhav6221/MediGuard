from pydantic import BaseModel
from typing import Optional, Dict, Any, List

# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: Optional[str] = None
    name: Optional[str] = None
    role: Optional[str] = None


# ---------- Verification ----------
class VerifyMedicationRequest(BaseModel):
    patient_code: str
    medicine_code: str
    administered_by: str  # user id (UUID)
    dose_given: str


class CheckResult(BaseModel):
    passed: bool
    message: str


class VerificationChecks(BaseModel):
    patient_valid: CheckResult
    medicine_valid: CheckResult
    not_expired: CheckResult
    prescription_match: CheckResult
    dose_match: CheckResult


class VerifyMedicationResponse(BaseModel):
    status: str  # PASS | MISMATCH | ALERT
    risk_level: str  # LOW | MEDIUM | HIGH
    reason: str
    recommended_action: str
    checks: VerificationChecks


# ---------- Patients ----------
class PatientResponse(BaseModel):
    id: str
    patient_code: str
    name: str
    dob: Optional[str] = None
    gender: Optional[str] = None
    ward: Optional[str] = None
    bed_no: Optional[str] = None
    allergies: List[str] = []
    created_at: Optional[str] = None


# ---------- Medicines ----------
class MedicineResponse(BaseModel):
    id: str
    medicine_code: str
    name: str
    generic_name: Optional[str] = None
    strength: str
    dosage_form: str
    manufacturer: Optional[str] = None
    expiry_date: str
    stock_qty: Optional[int] = None
    created_at: Optional[str] = None


# ---------- Prescriptions ----------
class PrescriptionResponse(BaseModel):
    id: str
    patient_id: str
    medicine_id: str
    dosage: str
    frequency: str
    route: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    prescribed_by: Optional[str] = None
    status: str
    created_at: Optional[str] = None


# ---------- Records ----------
class AdministrationRecordResponse(BaseModel):
    id: str
    prescription_id: Optional[str] = None
    verification_log_id: Optional[str] = None
    administered_by: Optional[str] = None
    dose_given: str
    administered_at: str
    notes: Optional[str] = None


# ---------- Alerts ----------
class AlertResponse(BaseModel):
    id: str
    verification_log_id: Optional[str] = None
    alert_type: str
    risk_level: str
    reason: str
    recommended_action: Optional[str] = None
    resolved: bool
    resolved_by: Optional[str] = None
    resolved_at: Optional[str] = None
    created_at: str


class AlertResolveResponse(BaseModel):
    id: str
    resolved: bool


# ---------- Dashboard ----------
class DashboardSummary(BaseModel):
    total_verifications: int
    pass_count: int
    alert_count: int
    mismatch_count: int


# ---------- Internal write helpers ----------
class VerificationLogCreate(BaseModel):
    patient_id: Optional[str] = None
    medicine_id: Optional[str] = None
    prescription_id: Optional[str] = None
    performed_by: Optional[str] = None
    status: str
    risk_level: str
    reason: str
    checks_json: Dict[str, Any]


class AlertCreate(BaseModel):
    verification_log_id: Optional[str] = None
    alert_type: str
    risk_level: str
    reason: str
    recommended_action: Optional[str] = None

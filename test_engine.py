import os
import sys
sys.path.insert(0, "backend")

for line in open("backend/.env", encoding="utf-8"):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ[k] = v

from services.verification_engine import verify_medication
from models.schemas import VerifyMedicationRequest

NURSE = "00000000-0000-0000-0000-000000000002"

cases = [
    ("S1 PASS",          "P001", "MED-2291", "500mg"),
    ("S2 WRONG_MED",     "P001", "MED-9002", "250mg"),
    ("S3 DOSE_MISMATCH", "P001", "MED-2291", "250mg"),
    ("S4 EXPIRED",       "P002", "MED-EXP1", "10ml"),
    ("S5 INACTIVE_RX",   "P002", "MED-3344", "10mg"),
]

for name, p, m, dose in cases:
    resp = verify_medication(VerifyMedicationRequest(
        patient_code=p, medicine_code=m, administered_by=NURSE, dose_given=dose))
    checks = resp.checks.model_dump(mode="json")
    failed = [k for k, v in checks.items() if not v["passed"]]
    print(f"[{name}] {resp.status} / {resp.risk_level}  failed={failed}")
    print("   reason:", resp.reason)
    print("   action:", resp.recommended_action)
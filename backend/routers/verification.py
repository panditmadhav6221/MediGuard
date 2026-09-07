from fastapi import APIRouter
from models.schemas import VerifyMedicationRequest, VerifyMedicationResponse
from services.verification_engine import verify_medication

router = APIRouter(tags=["Verification"])


@router.post("/verify-medication", response_model=VerifyMedicationResponse)
def verify(req: VerifyMedicationRequest):
    return verify_medication(req)

from fastapi import APIRouter, HTTPException
from db.supabase_client import supabase
from models.schemas import PatientResponse

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get("/{code}", response_model=PatientResponse)
def get_patient(code: str):
    result = (
        supabase.table("patients")
        .select("*")
        .eq("patient_code", code)
        .limit(1)
        .execute()
    )
    rows = result.data if result.data else []
    if not rows:
        raise HTTPException(status_code=404, detail=f"Patient '{code}' not found.")
    p = rows[0]
    return PatientResponse(
        id=p["id"],
        patient_code=p["patient_code"],
        name=p["name"],
        dob=p.get("dob"),
        gender=p.get("gender"),
        ward=p.get("ward"),
        bed_no=p.get("bed_no"),
        allergies=p.get("allergies", []),
        created_at=p.get("created_at"),
    )

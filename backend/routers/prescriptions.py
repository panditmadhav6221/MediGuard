from fastapi import APIRouter
from db.supabase_client import supabase
from models.schemas import PrescriptionResponse

router = APIRouter(prefix="/prescriptions", tags=["Prescriptions"])


@router.get("/patient/{patient_id}", response_model=list[PrescriptionResponse])
def get_prescriptions(patient_id: str):
    result = (
        supabase.table("prescriptions")
        .select("*")
        .eq("patient_id", patient_id)
        .execute()
    )
    rows = result.data if result.data else []
    return [
        PrescriptionResponse(
            id=r["id"],
            patient_id=r["patient_id"],
            medicine_id=r["medicine_id"],
            dosage=r["dosage"],
            frequency=r["frequency"],
            route=r.get("route", "Oral"),
            start_date=r.get("start_date"),
            end_date=r.get("end_date"),
            prescribed_by=r.get("prescribed_by"),
            status=r["status"],
            created_at=r.get("created_at"),
        )
        for r in rows
    ]

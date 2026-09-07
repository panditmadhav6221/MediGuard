from fastapi import APIRouter
from db.supabase_client import supabase
from models.schemas import AdministrationRecordResponse

router = APIRouter(prefix="/records", tags=["Records"])


@router.get("", response_model=list[AdministrationRecordResponse])
def get_records():
    result = (
        supabase.table("administration_records")
        .select("*")
        .order("administered_at", desc=True)
        .limit(50)
        .execute()
    )
    rows = result.data if result.data else []
    return [
        AdministrationRecordResponse(
            id=r["id"],
            prescription_id=r.get("prescription_id"),
            verification_log_id=r.get("verification_log_id"),
            administered_by=r.get("administered_by"),
            dose_given=r["dose_given"],
            administered_at=r["administered_at"],
            notes=r.get("notes"),
        )
        for r in rows
    ]

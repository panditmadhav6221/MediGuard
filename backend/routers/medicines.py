from fastapi import APIRouter, HTTPException
from db.supabase_client import supabase
from models.schemas import MedicineResponse

router = APIRouter(prefix="/medicines", tags=["Medicines"])


@router.get("/{code}", response_model=MedicineResponse)
def get_medicine(code: str):
    result = (
        supabase.table("medicines")
        .select("*")
        .eq("medicine_code", code)
        .limit(1)
        .execute()
    )
    rows = result.data if result.data else []
    if not rows:
        raise HTTPException(status_code=404, detail=f"Medicine '{code}' not found.")
    m = rows[0]
    return MedicineResponse(
        id=m["id"],
        medicine_code=m["medicine_code"],
        name=m["name"],
        generic_name=m.get("generic_name"),
        strength=m["strength"],
        dosage_form=m["dosage_form"],
        manufacturer=m.get("manufacturer"),
        expiry_date=m["expiry_date"],
        stock_qty=m.get("stock_qty"),
        created_at=m.get("created_at"),
    )

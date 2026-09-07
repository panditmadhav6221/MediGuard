from fastapi import APIRouter
from db.supabase_client import supabase
from models.schemas import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_summary():
    total_result = supabase.table("verification_logs").select("id", count="exact").execute()
    total = total_result.count or 0

    pass_result = (
        supabase.table("verification_logs")
        .select("id", count="exact")
        .eq("status", "PASS")
        .execute()
    )
    pass_count = pass_result.count or 0

    alert_result = (
        supabase.table("verification_logs")
        .select("id", count="exact")
        .eq("status", "ALERT")
        .execute()
    )
    alert_count = alert_result.count or 0

    mismatch_result = (
        supabase.table("verification_logs")
        .select("id", count="exact")
        .eq("status", "MISMATCH")
        .execute()
    )
    mismatch_count = mismatch_result.count or 0

    return DashboardSummary(
        total_verifications=total,
        pass_count=pass_count,
        alert_count=alert_count,
        mismatch_count=mismatch_count,
    )

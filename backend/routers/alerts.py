from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from db.supabase_client import supabase
from models.schemas import AlertResponse, AlertResolveResponse

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=list[AlertResponse])
def get_alerts():
    result = (
        supabase.table("alerts")
        .select("*")
        .eq("resolved", False)
        .order("created_at", desc=True)
        .execute()
    )
    rows = result.data if result.data else []
    return [
        AlertResponse(
            id=r["id"],
            verification_log_id=r.get("verification_log_id"),
            alert_type=r["alert_type"],
            risk_level=r["risk_level"],
            reason=r["reason"],
            recommended_action=r.get("recommended_action"),
            resolved=r["resolved"],
            resolved_by=r.get("resolved_by"),
            resolved_at=r.get("resolved_at"),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.patch("/{alert_id}/resolve", response_model=AlertResolveResponse)
def resolve_alert(alert_id: str):
    result = (
        supabase.table("alerts")
        .update({"resolved": True, "resolved_at": datetime.now(timezone.utc).isoformat()})
        .eq("id", alert_id)
        .execute()
    )
    rows = result.data if result.data else []
    if not rows:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found.")
    return AlertResolveResponse(id=alert_id, resolved=True)

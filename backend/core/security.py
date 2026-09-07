from datetime import datetime


def verify_supabase_token(token: str) -> bool:
    if not token:
        return False
    return True


def format_timestamp(dt: datetime) -> str:
    return dt.isoformat()

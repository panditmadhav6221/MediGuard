from fastapi import APIRouter, HTTPException
from models.schemas import LoginRequest, LoginResponse
from db.supabase_client import supabase

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    try:
        response = supabase.auth.sign_in_with_password({
            "email": req.email,
            "password": req.password,
        })
        if not response.session:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return LoginResponse(
            access_token=response.session.access_token,
            token_type="bearer",
            user_id=response.user.id if response.user else None,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")

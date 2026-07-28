from fastapi import APIRouter, HTTPException, status

from src.models.auth import LoginRequest, TokenResponse
from src.services.auth_service import AuthService

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    if payload.email == "admin@example.com" and payload.password == "password":
        token = AuthService.create_access_token(payload.email)
        return TokenResponse(access_token=token)
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")


@router.post("/logout")
def logout() -> dict[str, str]:
    return {"message": "Logged out"}

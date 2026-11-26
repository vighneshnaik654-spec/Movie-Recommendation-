from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.core.database import db_get_user_by_identifier, db_create_user
from app.core.auth import hash_password, verify_password, create_access_token, require_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    genres: Optional[List[str]] = []
    moods: Optional[List[str]] = []


class LoginRequest(BaseModel):
    username_or_email: str
    password: str


@router.post("/register")
def register_user(req: RegisterRequest):
    existing = db_get_user_by_identifier(req.username.strip()) or db_get_user_by_identifier(req.email.strip())
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already registered.")

    new_user = db_create_user(
        username=req.username.strip(),
        email=req.email.strip().lower(),
        hashed_pw=hash_password(req.password),
        genres=req.genres or [],
        moods=req.moods or []
    )

    token = create_access_token({"sub": str(new_user["id"]), "username": new_user["username"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": new_user["id"],
            "username": new_user["username"],
            "email": new_user["email"],
            "genres": new_user["genres"],
            "moods": new_user["moods"]
        }
    }


@router.post("/login")
def login_user(req: LoginRequest):
    ident = req.username_or_email.strip()
    user = db_get_user_by_identifier(ident)

    if not user or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password."
        )

    token = create_access_token({"sub": str(user["id"]), "username": user["username"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "genres": user["genres"],
            "moods": user["moods"]
        }
    }


@router.get("/me")
def get_current_user_profile(user: Dict[str, Any] = Depends(require_current_user)):
    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "genres": user["genres"],
        "moods": user["moods"],
        "created_at": user.get("created_at")
    }

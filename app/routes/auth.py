import logging

from fastapi import APIRouter, Depends
from google.genai import errors
from pydantic import ValidationError
from app.schemas.auth_schema import (RegisterRequest,LoginRequest)
from app.services.auth_service import auth_service
from app.core.security import get_current_user

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@router.post("/register", status_code=201)
async def register(request: RegisterRequest):
    return await auth_service.register(request)


@router.post("/login")
async def login(request: LoginRequest):
    return await auth_service.login(request)


@router.get("/profile")
async def profile(user=Depends(get_current_user)):
    return {"data": user}
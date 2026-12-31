import asyncio

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from app.repositories.user_repository import (user_repository)
from app.core.security import (hash_password, verify_password, create_access_token)


class AuthService:

    async def register(self, request):
        existing_user = (
            await user_repository.find_by_email(request.email)
        )

        if existing_user:

            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        hashed_password = await asyncio.to_thread( hash_password, request.password)

        try:

            user = await user_repository.create_user(
                request.name,
                request.email,
                hashed_password
            )

        except DuplicateKeyError:

            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        return {
            "message": "Registration successful",
            "data": {
                "id": user["_id"],
                "name": user["name"],
                "email": user["email"]
            }
        }


    async def login(self, request):

        user = await user_repository.find_by_email(
            request.email
        )

        if not user:

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        valid_password = await asyncio.to_thread(
            verify_password,
            request.password,
            user["password_hash"]
        )

        if not valid_password:

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        token = create_access_token(
            user["_id"]
        )

        return {
            "message": "Login successful",
            "data": {
                "user": {
                    "id": user["_id"],
                    "name": user["name"],
                    "email": user["email"]
                },
                "token": token,
                "token_type": "bearer"
            }
        }

auth_service = AuthService()
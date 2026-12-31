import os
import jwt
from datetime import (datetime,timedelta,timezone)
from dotenv import load_dotenv
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)
from app.repositories.user_repository import (
    user_repository
)

bearer_scheme = HTTPBearer(
    auto_error=False
)


load_dotenv()

password_hasher = PasswordHash.recommended()

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))

def hash_password(password):
    return password_hasher.hash(password)


def verify_password(password, hashed_password):
    return password_hasher.verify(password, hashed_password)



def create_access_token(user_id):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES)
    }
    return jwt.encode(payload,JWT_SECRET,algorithm=JWT_ALGORITHM)


def decode_access_token(token):
    return jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp"]}
    )

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired access token",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    if credentials is None:
        raise unauthorized
    try:
        payload = decode_access_token(
            credentials.credentials
        )
        user_id = payload["sub"]
    except jwt.InvalidTokenError:
        raise unauthorized
    user = await user_repository.find_by_id(
        user_id
    )

    if not user:
        raise unauthorized

    return {
        "id": user["_id"],
        "name": user["name"],
        "email": user["email"]
    }




from datetime import datetime, timezone
import secrets

from argon2 import PasswordHasher
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import (
    JWT_SECRET_KEY,
    JWT_ALGORITHM,
    REFRESH_TOKEN_EXPIRE_DAYS,
    # JWT_ACCESS_TOKEN_EXPIRE_MINUTES
)


password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        password_hasher.verify(password_hash, password)
        return True
    except Exception:
        return False

def create_access_token(user_id: int) -> str:
#     access_expire = datetime.now(timezone.utc) + timedelta(
#         minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES
#     )

    payload = {
        "sub": str(user_id),
        "type": "access",
        "jti": secrets.token_urlsafe(16),
        "iat": datetime.now(timezone.utc),
        # "exp": expire
    }

    token = jwt.encode(
        payload,
        JWT_SECRET_KEY, # type: ignore
        algorithm=JWT_ALGORITHM
    )

    return token

def create_refresh_token(user_id: int):

    refresh_expire = datetime.now(timezone.utc) + timedelta(
        minutes=REFRESH_TOKEN_EXPIRE_DAYS
    )

    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": secrets.token_urlsafe(16),
        "iat": datetime.now(timezone.utc),
        "exp": refresh_expire
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY, # type: ignore
        algorithm=JWT_ALGORITHM
    )

def decode_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        JWT_SECRET_KEY, # type: ignore
        algorithms=[JWT_ALGORITHM]
    )

    return payload

import hashlib
import hmac
import base64
import secrets

from datetime import datetime, timedelta, timezone

import jwt

from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.config import SECRET_KEY, TOKEN_TTL_MINUTES
from app.database import get_db
from app.models import AppUser


ALGORITHM = "HS256"
ITERATIONS = 600_000

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/token",
    auto_error=False
)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)

    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        ITERATIONS
    )

    digest = base64.b64encode(dk).decode()

    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt, digest = password_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            int(iterations)
        )

        calculated = base64.b64encode(dk).decode()

        return hmac.compare_digest(calculated, digest)

    except (ValueError, TypeError):
        return False


def create_access_token(user: AppUser) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user.id),
        "login": user.login,
        "role": user.role,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_TTL_MINUTES)
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> AppUser:

    if not token:
        token = request.cookies.get("access_token")

    error = HTTPException(
        status_code=401,
        detail="Необхідна авторизація",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if not token:
        raise error

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]}
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise error

    user = db.get(AppUser, user_id)

    if user is None:
        raise error

    return user


def require_roles(*roles: str):

    def checker(
        user: AppUser = Depends(get_current_user)
    ) -> AppUser:

        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail="Недостатньо прав доступу"
            )

        return user

    return checker

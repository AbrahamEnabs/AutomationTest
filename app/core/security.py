from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings


# --------------------------------------------------
# PASSWORD HASHING CONFIGURATION
# --------------------------------------------------

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


# --------------------------------------------------
# JWT CONFIGURATION
# --------------------------------------------------

SECRET_KEY = settings.SECRET_KEY

ALGORITHM = settings.JWT_ALGORITHM

ACCESS_TOKEN_EXPIRE_MINUTES = (
    settings.ACCESS_TOKEN_EXPIRE_MINUTES
)

REFRESH_TOKEN_EXPIRE_DAYS = (
    settings.REFRESH_TOKEN_EXPIRE_DAYS
)


# --------------------------------------------------
# PASSWORD MANAGEMENT
# --------------------------------------------------

def hash_password(password: str) -> str:
    """
    Hash a plain-text password.

    Never store plain-text passwords in the database.
    """

    if not password:
        raise ValueError("Password cannot be empty.")

    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Verify a plain-text password against its stored hash.
    """

    if not plain_password or not hashed_password:
        return False

    try:
        return pwd_context.verify(
            plain_password,
            hashed_password
        )

    except (ValueError, TypeError):
        return False


# --------------------------------------------------
# JWT TOKEN GENERATION
# --------------------------------------------------

def create_access_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
    additional_claims: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generate a JWT access token.

    The subject should uniquely identify the authenticated user.
    """

    if not subject:
        raise ValueError("Token subject cannot be empty.")

    now = datetime.now(timezone.utc)

    if expires_delta is None:
        expires_delta = timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

    expire = now + expires_delta

    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": expire,
        "type": "access"
    }

    if additional_claims:
        reserved_claims = {"sub", "iat", "exp", "type"}

        if reserved_claims.intersection(additional_claims):
            raise ValueError(
                "Additional claims cannot override reserved JWT claims."
            )

        payload.update(additional_claims)

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def create_refresh_token(
    subject: str,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Generate a JWT refresh token.

    Refresh tokens have a longer expiration period than access tokens.
    """

    if not subject:
        raise ValueError("Token subject cannot be empty.")

    now = datetime.now(timezone.utc)

    if expires_delta is None:
        expires_delta = timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        )

    expire = now + expires_delta

    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": expire,
        "type": "refresh"
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# --------------------------------------------------
# JWT TOKEN VERIFICATION
# --------------------------------------------------

def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate a JWT token.

    Raises JWTError if the token is invalid or expired.
    """

    if not token:
        raise JWTError("Token is empty.")

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

    if not payload.get("sub"):
        raise JWTError("Token subject is missing.")

    return payload


def verify_access_token(token: str) -> Dict[str, Any]:
    """
    Verify that a token is a valid access token.
    """

    payload = decode_token(token)

    if payload.get("type") != "access":
        raise JWTError("Invalid access token.")

    return payload


def verify_refresh_token(token: str) -> Dict[str, Any]:
    """
    Verify that a token is a valid refresh token.
    """

    payload = decode_token(token)

    if payload.get("type") != "refresh":
        raise JWTError("Invalid refresh token.")

    return payload


# --------------------------------------------------
# CURRENT TOKEN INFORMATION
# --------------------------------------------------

def get_token_subject(token: str) -> Optional[str]:
    """
    Retrieve the subject/user identifier from a valid token.
    """

    try:
        payload = decode_token(token)

        return payload.get("sub")

    except JWTError:
        return None
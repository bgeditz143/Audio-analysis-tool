from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.db import mongo
from app.models import Role

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def hash_password(p: str) -> str:
    return pwd_context.hash(p)


def verify_password(p: str, hashed: str) -> bool:
    return pwd_context.verify(p, hashed)


def create_access_token(sub: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": sub, "role": role, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """Returns the user document (dict) for the bearer token."""
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials"
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise credentials_exc
    except JWTError:
        raise credentials_exc
    user = mongo.users().find_one({"_id": user_id})
    if not user or not user.get("is_active", False):
        raise credentials_exc
    return user


def require_roles(*roles: Role):
    """Route dependency enforcing role membership."""
    allowed = {r.value for r in roles}

    def checker(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user

    return checker


def can_access_call(user: dict, call: dict) -> bool:
    """Object-level authorization. MRs only see their own calls."""
    role = user.get("role")
    if role in (Role.ADMIN.value, Role.COMPLIANCE.value):
        return True
    if role == Role.MANAGER.value:
        # Manager sees calls from their direct reports (or their own).
        if call["uploader_id"] == user["_id"]:
            return True
        uploader = mongo.users().find_one({"_id": call["uploader_id"]}, {"manager_id": 1})
        return bool(uploader and uploader.get("manager_id") == user["_id"])
    return call["uploader_id"] == user["_id"]

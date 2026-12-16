import secrets
from hashlib import sha256

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from database.models import Farmer

bearer = HTTPBearer(auto_error=False)


def token_hash(token):
    return sha256(token.encode("utf-8")).hexdigest()


def provision(session, handle, role):
    if role not in {"farmer", "expert"}:
        raise ValueError("Invalid account role.")
    token = secrets.token_urlsafe(32)
    account = session.scalar(select(Farmer).where(Farmer.handle == handle))
    if account is None:
        account = Farmer(handle=handle, role=role, token_hash=token_hash(token))
        session.add(account)
    elif account.role != role:
        raise ValueError("Account already exists with a different role.")
    else:
        account.token_hash = token_hash(token)
        account.active = True
    session.commit()
    return token


def authenticate(session, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None or credentials.scheme.lower() != "bearer" or len(credentials.credentials) != 43:
        raise HTTPException(401, "Bearer credentials required.", headers={"WWW-Authenticate": "Bearer"})
    account = session.scalar(select(Farmer).where(Farmer.token_hash == token_hash(credentials.credentials),
                                                  Farmer.active.is_(True)))
    if account is None:
        raise HTTPException(401, "Invalid credentials.", headers={"WWW-Authenticate": "Bearer"})
    return account


def require_role(account, role):
    if account.role != role:
        raise HTTPException(403, f"Requires {role} role.")
    return account

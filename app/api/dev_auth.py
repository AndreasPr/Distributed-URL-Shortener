"""Offer two seeded identities for local authentication exercises.

The mode guard hides both endpoints in production. These routes do not contact
an external identity provider.
"""

import time
from typing import Literal

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Response
import jwt
from pydantic import BaseModel
from pydantic import ConfigDict
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.services.jwt_auth import InvalidToken
from app.services.jwt_auth import local_key
from app.services.user_auth import DEMO_USERS
from app.services.user_auth import seed_demo_users
from app.services.user_auth import user_principal

router = APIRouter(prefix="/auth", tags=["Local demo authentication"])


def local_only() -> None:
    """Hide demo authentication unless local mode is explicitly active.

    Raises:
        HTTPException: 404 for production or another authentication mode.
    """
    if settings.AUTH_MODE != "local" or settings.ENVIRONMENT == "production":
        raise HTTPException(404, "Not found")


class DevLogin(BaseModel):
    """Select the local owner or viewer account. The owner is the default."""

    model_config = ConfigDict(extra="forbid")
    user: Literal["owner", "viewer"] = "owner"


@router.get("/dev-users", dependencies=[Depends(local_only)])
def dev_users(
    response: Response, db: Session = Depends(get_db)
) -> list[dict[str, str]]:
    """List the accounts available for local sign-in.

    \f

    Args:
        response: Receives a no-store directive.
        db: Session used to ensure the demo accounts exist.

    Returns:
        Configured account names paired with their subject IDs.
    """
    response.headers["Cache-Control"] = "no-store"
    seed_demo_users(db)
    return [
        {"name": name, "id": subject} for name, subject in DEMO_USERS.items()
    ]


@router.post("/dev-login", dependencies=[Depends(local_only)])
def dev_login(
    body: DevLogin, response: Response, db: Session = Depends(get_db)
) -> dict:
    """Sign in as a local demo user for 15 minutes.

    \f

    Args:
        body: Selected demo role.
        response: Prevents caching a successful login.
        db: Session for seeding accounts and checking the selected identity.

    Returns:
        Signed bearer credential, token type and lifetime in seconds.

    Raises:
        HTTPException: 401 if the selected subject cannot establish a
            principal.
    """
    seed_demo_users(db)
    now = int(time.time())
    claims = {
        "sub": DEMO_USERS[body.user],
        "iss": "relaymark-local",
        "aud": "relaymark-demo",
        "iat": now,
        "nbf": now,
        "exp": now + 900,
    }
    try:
        user_principal(db, claims)
    except InvalidToken:
        raise HTTPException(
            401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"}
        ) from None
    response.headers["Cache-Control"] = "no-store"
    return {
        "access_token": jwt.encode(claims, local_key(), algorithm="RS256"),
        "token_type": "bearer",
        "expires_in": 900,
    }

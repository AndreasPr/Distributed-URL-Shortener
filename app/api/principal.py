"""Represent authenticated callers and their workspace permissions.

Permission checks use an established role and credential scopes. They do not
authenticate a request or verify ownership of an individual link.
"""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

Role = Literal["viewer", "member", "admin", "owner"]
READ = frozenset({"links:read", "analytics:read", "workspaces:read"})
MEMBER = READ | {"links:create", "links:edit_own"}
ADMIN = MEMBER | {"links:manage", "keys:manage", "review:manage"}
ROLE_PERMISSIONS = {
    "viewer": READ,
    "member": MEMBER,
    "admin": ADMIN,
    "owner": ADMIN
    | {
        "members:manage",
        "billing:manage",
        "workspace:delete",
        "workspaces:create",
    },
}


@dataclass(frozen=True)
class Principal:
    """Bind one immutable caller identity to one workspace.

    Attributes:
        workspace_id: UUID of the active tenant.
        role: Membership role or the role derived from key scopes.
        scopes: Immutable grants that can further restrict a key.
        auth_method: Credential kind selecting exactly one identifier.
        user_id: Human subject UUID for a signed-in user only.
        api_key_id: Key identifier for machine authentication only.
        platform_admin: Independent platform grant, never implied by ownership.
        email_verified: Confirmation state used for human writes.
    """

    workspace_id: str
    role: Role
    scopes: frozenset[str]
    auth_method: Literal["api_key", "user"]
    user_id: str | None = None
    api_key_id: int | None = None
    platform_admin: bool = False
    email_verified: bool = False

    def __post_init__(self) -> None:
        """Reject ambiguous or malformed principal identities.

        Raises:
            ValueError: A UUID, role, authentication method or identifier
                combination is invalid.
        """
        UUID(self.workspace_id)
        if self.role not in ROLE_PERMISSIONS:
            raise ValueError("Unknown principal role")
        if self.auth_method == "api_key":
            if self.api_key_id is None or self.user_id is not None:
                raise ValueError("API-key principal requires only api_key_id")
        elif self.auth_method == "user":
            if self.user_id is None or self.api_key_id is not None:
                raise ValueError("User principal requires only user_id")
            UUID(self.user_id)
        else:
            raise ValueError("Unknown authentication method")

    @property
    def rate_identity(self) -> str:
        """Separate user and key identifiers in rate-limit buckets."""
        return (
            f"user:{self.user_id}"
            if self.auth_method == "user"
            else f"key:{self.api_key_id}"
        )

    @property
    def id(self) -> str | int:
        """Return the key number or user UUID without the rate-limit prefix."""
        return (
            self.api_key_id
            if self.api_key_id is not None
            else str(self.user_id)
        )

    def allows(self, permission: str) -> bool:
        """Intersect role permissions with the scope of a machine credential.

        Args:
            permission: Operation name to check within the current workspace.

        Returns:
            False for an unknown operation. Users need only the role grant.
            Admin scope satisfies the scope check, never a missing role grant.
        """
        if permission not in ROLE_PERMISSIONS[self.role]:
            return False
        scope = (
            "read"
            if permission in READ
            else (
                "write"
                if permission in {"links:create", "links:edit_own"}
                else "admin"
            )
        )
        return (
            self.auth_method == "user"
            or scope in self.scopes
            or "admin" in self.scopes
        )

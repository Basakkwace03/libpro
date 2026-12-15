"""
==========================================================
Library Pro Management System

Centralized Role-Based Access Control (RBAC)

Every protected endpoint should use these permission
functions instead of hardcoding role names.
==========================================================
"""

from fastapi import Depends, HTTPException

from auth.dependencies import get_current_user
from models.user import User

from core.constants import UserRole


# ==========================================================
# Generic Role Checker
# ==========================================================

def require_roles(*allowed_roles):
    """
    Restrict an endpoint to one or more user roles.

    Example:

    @router.get(...)
    def endpoint(
        current_user=Depends(
            require_roles(
                UserRole.LIBRARIAN,
                UserRole.ADMIN
            )
        )
    )
    """

    def role_checker(
        current_user: User = Depends(get_current_user)
    ):

        if current_user.role not in allowed_roles:

            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action."
            )

        return current_user

    return role_checker


# ==========================================================
# Convenience Permission Functions
# ==========================================================

require_admin = require_roles(
    UserRole.ADMIN
)

require_librarian = require_roles(
    UserRole.LIBRARIAN
)

require_member = require_roles(
    UserRole.MEMBER
)

require_staff = require_roles(
    UserRole.ADMIN,
    UserRole.LIBRARIAN
)

require_authenticated = get_current_user

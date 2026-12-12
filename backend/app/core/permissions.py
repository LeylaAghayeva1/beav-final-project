"""Who may do what inside an organization (FR-15).

Kept in one small file so the rules are easy to find and change.
"""

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "owner": {"manage_org", "invite", "manage_forms", "review", "manage_groups", "view_analytics"},
    "manager": {"manage_forms", "review", "manage_groups", "view_analytics"},
    "reviewer": {"review", "view_analytics"},
}

# The owner role is given when an organization is created, never through an invitation.
INVITABLE_ROLES = ("manager", "reviewer")


def permissions_for(role: str) -> list[str]:
    return sorted(ROLE_PERMISSIONS.get(role, set()))


def role_allows(role: str, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, set())

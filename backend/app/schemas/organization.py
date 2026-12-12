"""Request bodies for organizations, members and invitations (FR-15)."""
from typing import Literal, Optional

from pydantic import Field

from .common import Strict

class OrgCreate(Strict):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)


class OrgUpdate(Strict):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)


class InviteCreate(Strict):
    role: Literal["manager", "reviewer"]


class RoleChange(Strict):
    role: Literal["manager", "reviewer"]

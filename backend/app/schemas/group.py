"""Request bodies for groups, chat messages and reports (FR-07, FR-08)."""
from typing import Literal, Optional

from pydantic import Field, field_validator

from .common import Strict, clean_tags

class GroupCreate(Strict):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    tags: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("tags")
    @classmethod
    def _tags(cls, v):
        return clean_tags(v)


class MessageIn(Strict):
    body: str = Field(min_length=1, max_length=2000)


class ReportIn(Strict):
    target_type: Literal["message", "group", "form", "user", "other"]
    target_id: Optional[int] = None
    reason: str = Field(min_length=5, max_length=1000)

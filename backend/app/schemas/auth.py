"""Request bodies for accounts, Telegram verification and profile (FR-01, FR-02, FR-09)."""
from typing import Literal, Optional

from pydantic import Field, field_validator

from .common import Strict, clean_tags

class RegisterIn(Strict):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.]+$")
    display_name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    account_type: Literal["volunteer", "organization"]


class LoginIn(Strict):
    username: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=128)


class DevVerifyIn(Strict):
    telegram_id: str = Field(min_length=3, max_length=20, pattern=r"^[0-9]+$")
    telegram_username: Optional[str] = Field(default=None, max_length=64)


class ProfileUpdate(Strict):
    display_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    bio: Optional[str] = Field(default=None, max_length=600)
    city: Optional[str] = Field(default=None, max_length=80)
    interests: Optional[list[str]] = Field(default=None, max_length=12)
    skills: Optional[list[str]] = Field(default=None, max_length=12)

    @field_validator("interests", "skills")
    @classmethod
    def _tags(cls, v):
        return clean_tags(v) if v is not None else v


class PasswordChange(Strict):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

"""Shared pieces for request bodies.

Every request body class inherits Strict: extra="forbid" rejects unknown fields
(typos and fields like "role": "admin" get a clear 400), and spaces around text are trimmed.
"""
from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def clean_tags(values: list[str]) -> list[str]:
    """Lower-case, trim, remove duplicates, max 12 tags of max 30 characters."""
    seen, out = set(), []
    for v in values:
        t = v.strip().lower()
        if t and t not in seen:
            seen.add(t)
            out.append(t[:30])
    return out[:12]

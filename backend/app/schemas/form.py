"""Request bodies for forms and applications (FR-03, FR-04, FR-05)."""
from datetime import date
from typing import Literal, Optional

from pydantic import ConfigDict, Field, StrictBool, StrictInt, StrictStr, field_validator, model_validator

from .common import Strict, clean_tags

# Form rules follow our Assignment 2 prototype (api-prototype/beav-api/app/schemas.py):
# strict types (capacity "40" as text is rejected), title 3-100 chars, capacity 1-10000,
# at least one question, status draft/published/closed, and the server-owned fields
# (id, ownerId/org_id, createdAt, updatedAt) are not accepted in the body.
# beav adds more question types; the prototype's "text" type still works (= short_text).
FormStatus = Literal["draft", "published", "closed"]
QuestionType = Literal["text", "short_text", "long_text", "single_choice", "multi_choice", "number", "yes_no"]


class Question(Strict):
    """One question a volunteer will answer, e.g. "Full name"."""
    id: Optional[StrictStr] = Field(default=None, min_length=1, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    label: StrictStr = Field(min_length=1, max_length=200)
    type: QuestionType = "text"
    required: StrictBool = False
    options: list[StrictStr] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def _options(self):
        if self.type == "text":
            self.type = "short_text"
        self.options = [o.strip() for o in self.options if o.strip()]
        if self.type in ("single_choice", "multi_choice") and len(self.options) < 2:
            raise ValueError(f"Question '{self.label}' needs at least 2 options.")
        if self.type not in ("single_choice", "multi_choice"):
            self.options = []
        return self


class FormBase(Strict):
    # populate_by_name: the prototype's camelCase "eventDate" and beav's "event_date" both work
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    title: StrictStr = Field(min_length=3, max_length=100)
    description: Optional[StrictStr] = Field(default="", max_length=3000)
    location: Optional[StrictStr] = Field(default="", max_length=120)
    event_date: Optional[date] = Field(default=None, alias="eventDate")
    capacity: Optional[StrictInt] = Field(default=None, ge=1, le=10000)
    status: Optional[FormStatus] = None
    tags: list[StrictStr] = Field(default_factory=list, max_length=12)
    questions: list[Question] = Field(min_length=1, max_length=50)

    @field_validator("tags")
    @classmethod
    def _tags(cls, v):
        return clean_tags(v)

    @field_validator("description", "location")
    @classmethod
    def _none_to_empty(cls, v):
        return v or ""

    @model_validator(mode="after")
    def _question_ids(self):
        """Give questions without an id one (q1, q2, ...) and make sure ids are unique."""
        used = {q.id for q in self.questions if q.id}
        n = 0
        for q in self.questions:
            if not q.id:
                n += 1
                while f"q{n}" in used:
                    n += 1
                q.id = f"q{n}"
                used.add(q.id)
        ids = [q.id for q in self.questions]
        if len(ids) != len(set(ids)):
            raise ValueError("Question ids must be unique.")
        return self

    def fields(self) -> dict:
        """Data to store on the Form row (status is handled separately)."""
        data = self.model_dump(exclude={"status"})
        data["questions"] = [q.model_dump() for q in self.questions]
        return data


class FormCreate(FormBase):
    """Body for POST /api/v1/organizations/{org_id}/forms. status defaults to draft."""


class FormUpdate(FormBase):
    """Body for PUT /api/v1/forms/{id}.
    PUT means "replace the whole form", so it needs the same fields and the
    same rules as create. Inheriting keeps them identical (prototype idea).
    If status is left out, the form keeps its current status.
    """


class SubmissionIn(Strict):
    answers: dict[str, str | int | float | bool | list[str] | None] = Field(default_factory=dict)


class SubmissionReview(Strict):
    status: Literal["pending", "accepted", "waitlisted", "rejected"]
    note: str = Field(default="", max_length=1000)

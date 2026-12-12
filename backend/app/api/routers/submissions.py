"""HTTP routes: applying (FR-04), reviewing applications (FR-05) and history (FR-10)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import success
from ...models import User
from ...schemas.form import SubmissionIn, SubmissionReview
from ...services import form_service, submission_service
from .. import serializers as S
from ..deps import verified_user, volunteer_user

router = APIRouter(tags=["applications"])


# ---------------------------------------------------------------- volunteers

@router.post("/forms/{form_id}/submissions", status_code=201)
def apply(form_id: int, body: SubmissionIn, user: User = Depends(volunteer_user), db: Session = Depends(get_db)):
    sub = submission_service.apply(db, user, form_id, body.answers)
    msg = ("The form is full, so you're on the waitlist. We'll let you know if a spot opens."
           if sub.status == "waitlisted" else "Application sent! You'll get a notification when it's reviewed.")
    return success(S.submission(sub), msg, status_code=201)


@router.get("/me/submissions")
def my_submissions(user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success([S.submission(s, with_form=True) for s in submission_service.mine(db, user)])


@router.put("/submissions/{submission_id}")
def edit_my_submission(submission_id: int, body: SubmissionIn, user: User = Depends(volunteer_user),
                       db: Session = Depends(get_db)):
    return success(S.submission(submission_service.edit_mine(db, user, submission_id, body.answers)),
                   "Answers updated.")


@router.post("/submissions/{submission_id}/withdraw")
def withdraw(submission_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(S.submission(submission_service.withdraw(db, user, submission_id)), "Application withdrawn.")


@router.get("/me/history", tags=["history"])
def history(user: User = Depends(verified_user), db: Session = Depends(get_db)):
    h = submission_service.history(db, user)
    return success({"stats": h["stats"],
                    "upcoming": [S.submission(s, with_form=True) for s in h["upcoming"]],
                    "past": [S.submission(s, with_form=True) for s in h["past"]]})


# ---------------------------------------------------------------- organizations

@router.get("/forms/{form_id}/submissions")
def list_submissions(form_id: int, status: str = "", user: User = Depends(verified_user),
                     db: Session = Depends(get_db)):
    f, rows = submission_service.list_for_review(db, user, form_id, status)
    return success([S.submission(s, with_applicant=True) for s in rows],
                   meta={"form": S.form(f, form_service.taken(db, f))})


@router.patch("/submissions/{submission_id}")
def review(submission_id: int, body: SubmissionReview, user: User = Depends(verified_user),
           db: Session = Depends(get_db)):
    s = submission_service.review(db, user, submission_id, body.status, body.note)
    return success(S.submission(s, with_applicant=True), "Application updated.")

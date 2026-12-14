"""Hand out spots on a form one request at a time, so two people can't take the last spot together.

The problem: "count taken spots" and "save the application" are two steps. Without protection,
two requests can both count "1 spot left" before either saves, and both become `pending`.

The fix: everything between counting and saving runs inside `allocation_lock(db, form_id)`:
  1. a lock per form inside this server process (works on SQLite and PostgreSQL), and
  2. on PostgreSQL, also `SELECT ... FOR UPDATE` on the form row, which makes requests in OTHER
     processes/servers wait too (SQLite ignores FOR UPDATE).

Guarantee: with SQLite, safe as long as ONE backend process uses the database file (our setup:
one `uvicorn` process). Several workers or servers need PostgreSQL. The caller must commit (or roll
back) before leaving the `with` block, so the next request counts the saved result.
"""
import threading
from collections import defaultdict
from contextlib import contextmanager

from sqlalchemy.orm import Session

from ..repositories import form_repo

_guard = threading.Lock()
_locks: dict[int, threading.Lock] = defaultdict(threading.Lock)


def _lock_for(form_id: int) -> threading.Lock:
    with _guard:  # defaultdict creation itself must not race
        return _locks[form_id]


@contextmanager
def allocation_lock(db: Session, form_id: int):
    with _lock_for(form_id):
        form_repo.lock_form_row(db, form_id)
        try:
            yield
        except Exception:
            db.rollback()
            raise

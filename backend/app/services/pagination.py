"""Cut a list into pages (prototype meta: total, page, perPage + pages for the website)."""
from dataclasses import dataclass, field


@dataclass
class Page:
    items: list
    total: int
    page: int
    per_page: int
    extra: dict = field(default_factory=dict)  # numbers the page needs, e.g. taken spots per form

    @property
    def meta(self) -> dict:
        pages = max((self.total + self.per_page - 1) // self.per_page, 1)
        return {"total": self.total, "page": self.page, "perPage": self.per_page, "pages": pages}


def paginate(rows: list, page: int, per_page: int) -> Page:
    start = (page - 1) * per_page
    return Page(items=rows[start:start + per_page], total=len(rows), page=page, per_page=per_page)

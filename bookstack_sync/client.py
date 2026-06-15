import requests
from datetime import datetime
from typing import Generator, Optional
from urllib.parse import urljoin

from bookstack_sync.models import Book, Chapter, Page
from bookstack_sync.config import BookStackConfig


PAGE_SIZE = 100


class BookStackClient:
    def __init__(self, config: BookStackConfig):
        self.base_url = config.base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Token {config.token_id}:{config.token_secret}",
            "Content-Type": "application/json",
        })

    def _get(self, path: str, params: Optional[dict] = None) -> dict:
        url = urljoin(self.base_url + "/", path.lstrip("/"))
        resp = self.session.get(url, params=params)
        resp.raise_for_status()
        return resp.json()

    def _paginate(self, path: str, params: Optional[dict] = None) -> Generator[dict, None, None]:
        params = dict(params or {})
        params.setdefault("count", PAGE_SIZE)
        fetch_all = params.pop("fetch_all", True)

        while True:
            data = self._get(path, params)
            for item in data.get("data", []):
                yield item
            if not fetch_all:
                break
            next_link = data.get("links", {}).get("next")
            if not next_link:
                break
            params["offset"] = data.get("offset", 0) + data.get("count", PAGE_SIZE)

    def _parse_dt(self, raw: Optional[str]) -> Optional[datetime]:
        if not raw:
            return None
        for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(raw, fmt)
            except ValueError:
                continue
        raise ValueError(f"Cannot parse datetime: {raw}")

    def list_books(self) -> Generator[Book, None, None]:
        for item in self._paginate("/api/books"):
            yield Book(
                id=item["id"],
                name=item["name"],
                slug=item["slug"],
                description=item.get("description", ""),
                created_at=self._parse_dt(item.get("created_at")),
                updated_at=self._parse_dt(item.get("updated_at")),
            )

    def list_chapters(self, book_id: int) -> Generator[Chapter, None, None]:
        for item in self._paginate(f"/api/books/{book_id}/chapters"):
            yield Chapter(
                id=item["id"],
                book_id=book_id,
                name=item["name"],
                slug=item["slug"],
                description=item.get("description", ""),
                priority=item.get("priority", 0),
                created_at=self._parse_dt(item.get("created_at")),
                updated_at=self._parse_dt(item.get("updated_at")),
            )

    def list_pages(self, book_id: int) -> Generator[Page, None, None]:
        for item in self._paginate(f"/api/books/{book_id}/pages"):
            yield self._to_page(item, book_id)

    def list_chapter_pages(self, book_id: int, chapter_id: int) -> Generator[Page, None, None]:
        for item in self._paginate(f"/api/books/{book_id}/chapters/{chapter_id}/pages"):
            yield self._to_page(item, book_id, chapter_id)

    def get_page(self, page_id: int) -> Page:
        item = self._get(f"/api/pages/{page_id}")
        return self._to_page(item, item.get("book_id"))

    def _to_page(self, item: dict, book_id: int, chapter_id: Optional[int] = None) -> Page:
        return Page(
            id=item["id"],
            book_id=book_id,
            chapter_id=chapter_id or item.get("chapter_id"),
            name=item["name"],
            slug=item["slug"],
            html=item.get("html", ""),
            markdown=item.get("markdown", ""),
            created_at=self._parse_dt(item.get("created_at")),
            updated_at=self._parse_dt(item.get("updated_at")),
        )

    def list_updated_pages(self, since: datetime) -> Generator[Page, None, None]:
        params = {"updated_at": since.strftime("%Y-%m-%dT%H:%M:%S"), "count": PAGE_SIZE}
        for item in self._paginate("/api/pages", params):
            yield self._to_page(item, item.get("book_id"))

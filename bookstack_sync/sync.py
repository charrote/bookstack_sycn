import json
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from bookstack_sync.config import Config
from bookstack_sync.client import BookStackClient
from bookstack_sync.parser import ContentParser
from bookstack_sync.chunker import Chunker
from bookstack_sync.models import Book, Chapter, Page, Chunk, SyncState


class SyncEngine:
    def __init__(self, config: Config):
        self.config = config
        self.client = BookStackClient(config.bookstack)
        self.parser = ContentParser()
        self.chunker = Chunker(
            chunk_size=config.sync.chunk_size,
            chunk_overlap=config.sync.chunk_overlap,
        )
        self.state = SyncState()
        self._loaded_pages: dict[int, tuple[Book, Optional[Chapter], Page]] = {}

    def run_full(self) -> list[Chunk]:
        self.state = SyncState()
        return self._sync_all()

    def run_incremental(self) -> list[Chunk]:
        self._load_state()
        return self._sync_all(incremental=True)

    def _sync_all(self, incremental: bool = False) -> list[Chunk]:
        all_chunks: list[Chunk] = []
        books = list(self.client.list_books())

        for book in books:
            book_page_map: dict[int, list[Page]] = {}

            chapters = list(self.client.list_chapters(book.id))
            chapter_map = {ch.id: ch for ch in chapters}

            for chapter in chapters:
                pages = list(self.client.list_chapter_pages(book.id, chapter.id))
                for page in pages:
                    book_page_map.setdefault(page.id, []).append(page)

            uncategorized_pages = list(self.client.list_pages(book.id))

            all_pages: list[tuple[Optional[Chapter], Page]] = []
            processed_ids = set()

            for page in uncategorized_pages:
                if page.id in processed_ids:
                    continue
                processed_ids.add(page.id)
                all_pages.append((None, page))

            for page_list in book_page_map.values():
                for page in page_list:
                    if page.id not in processed_ids:
                        processed_ids.add(page.id)
                        ch = chapter_map.get(page.chapter_id)
                        all_pages.append((ch, page))

            for chapter, page in all_pages:
                if incremental:
                    page_updated = page.updated_at
                    last_updated = self.state.updated_at.get(page.id)
                    if last_updated and page_updated and page_updated.isoformat() <= last_updated:
                        continue

                if not page.markdown and page.html:
                    page.markdown = self.parser.html_to_markdown(page.html)

                page_url = f"{self.config.bookstack.base_url}/books/{book.slug}"
                if chapter:
                    page_url += f"/chapter/{chapter.slug}"
                page_url += f"/{page.slug}"

                chunks = self.chunker.chunk_page(
                    page,
                    book_name=book.name,
                    chapter_name=chapter.name if chapter else "",
                    page_url=page_url,
                )
                all_chunks.extend(chunks)

                if incremental and page.updated_at:
                    self.state.updated_at[page.id] = page.updated_at.isoformat()

        if incremental:
            self._save_state()

        return all_chunks

    def _load_state(self):
        state_file = Path(self.config.sync.state_file)
        if state_file.exists():
            raw = json.loads(state_file.read_text(encoding="utf-8"))
            self.state = SyncState(
                updated_at={int(k): v for k, v in raw.get("updated_at", {}).items()}
            )

    def _save_state(self):
        state_file = Path(self.config.sync.state_file)
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(
            json.dumps({"updated_at": self.state.updated_at}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def export_json(self, chunks: list[Chunk], output_path: Optional[str] = None) -> str:
        data = [
            {
                "id": c.id,
                "book_id": c.book_id,
                "chapter_id": c.chapter_id,
                "page_id": c.page_id,
                "title": c.title,
                "content": c.content,
                "url": c.url,
                "updated_at": c.updated_at,
                "hierarchy": c.hierarchy,
            }
            for c in chunks
        ]
        result = json.dumps(data, indent=2, ensure_ascii=False)
        if output_path:
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(result, encoding="utf-8")
        return result

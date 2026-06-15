import re
import uuid
from typing import Optional

from bookstack_sync.models import Page, Chunk


HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)


def _estimate_tokens(text: str) -> int:
    return len(text) // 4


class Chunker:
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 64):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_page(
        self,
        page: Page,
        book_name: str = "",
        chapter_name: str = "",
        page_url: str = "",
    ) -> list[Chunk]:
        if not page.markdown and not page.html:
            return []

        content = page.markdown if page.markdown else page.html
        sections = self._split_by_headings(content)
        chunks = []
        buffer = ""
        buffer_heading = ""

        for heading, body in sections:
            section_text = f"{heading}\n{body}" if heading else body
            section_tokens = _estimate_tokens(section_text)

            if section_tokens > self.chunk_size:
                if buffer:
                    chunks.append(self._make_chunk(
                        buffer, buffer_heading, page, book_name, chapter_name, page_url
                    ))
                    buffer = ""
                    buffer_heading = ""
                sub_chunks = self._split_by_tokens(section_text, heading)
                for sc in sub_chunks:
                    chunks.append(self._make_chunk(
                        sc, heading, page, book_name, chapter_name, page_url
                    ))
                continue

            new_buffer = f"{buffer}\n\n{section_text}" if buffer else section_text
            if _estimate_tokens(new_buffer) > self.chunk_size:
                chunks.append(self._make_chunk(
                    buffer, buffer_heading, page, book_name, chapter_name, page_url
                ))
                buffer = section_text
                buffer_heading = heading
            else:
                buffer = new_buffer
                if heading and not buffer_heading:
                    buffer_heading = heading

        if buffer:
            chunks.append(self._make_chunk(
                buffer, buffer_heading, page, book_name, chapter_name, page_url
            ))

        return chunks

    def _split_by_headings(self, content: str) -> list[tuple[str, str]]:
        matches = list(HEADING_PATTERN.finditer(content))
        if not matches:
            return [("", content)]

        sections = []
        for i, match in enumerate(matches):
            heading = match.group(0)
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
            body = content[start:end].strip()
            sections.append((heading, body))

        return sections

    def _split_by_tokens(self, text: str, heading: str) -> list[str]:
        words = text.split()
        chunks = []
        i = 0
        while i < len(words):
            end = i + self.chunk_size * 4
            chunk_text = " ".join(words[i:end])
            chunks.append(f"{heading}\n{chunk_text}" if heading else chunk_text)
            overlap_start = max(i, end - self.chunk_overlap * 4)
            i = end - (self.chunk_overlap * 4 if i + len(words) > end else 0)
            i = max(i, overlap_start)
        return chunks

    def _make_chunk(
        self,
        content: str,
        heading: str,
        page: Page,
        book_name: str,
        chapter_name: str,
        page_url: str,
    ) -> Chunk:
        hierarchy = [book_name] if book_name else []
        if chapter_name:
            hierarchy.append(chapter_name)
        hierarchy.append(page.name)

        title = heading.strip("# ").strip() if heading else page.name

        return Chunk(
            id=str(uuid.uuid4()),
            book_id=page.book_id,
            chapter_id=page.chapter_id,
            page_id=page.id,
            title=title,
            content=content.strip(),
            url=page_url,
            updated_at=page.updated_at.isoformat() if page.updated_at else "",
            hierarchy=hierarchy,
        )

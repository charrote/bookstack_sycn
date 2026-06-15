from datetime import datetime
from bookstack_sync.models import Page
from bookstack_sync.chunker import Chunker, _estimate_tokens


def test_estimate_tokens():
    assert _estimate_tokens("a" * 400) == 100


def test_chunk_simple_page():
    page = Page(
        id=1, book_id=1, chapter_id=None, name="Test Page",
        slug="test-page", html="", markdown="# Title\n\nSome content here",
        created_at=datetime.now(), updated_at=datetime.now(),
    )
    chunker = Chunker(chunk_size=512)
    chunks = chunker.chunk_page(page, book_name="My Book")
    assert len(chunks) == 1
    assert chunks[0].title == "Title"
    assert chunks[0].page_id == 1
    assert chunks[0].hierarchy == ["My Book", "Test Page"]


def test_chunk_large_page():
    content = "# Section 1\n\n" + "word " * 500 + "\n\n# Section 2\n\n" + "word " * 500
    page = Page(
        id=2, book_id=1, chapter_id=1, name="Large Page",
        slug="large-page", html="", markdown=content,
        created_at=datetime.now(), updated_at=datetime.now(),
    )
    chunker = Chunker(chunk_size=512)
    chunks = chunker.chunk_page(page, book_name="Book", chapter_name="Chapter")
    assert len(chunks) >= 2
    assert all(c.hierarchy == ["Book", "Chapter", "Large Page"] for c in chunks)

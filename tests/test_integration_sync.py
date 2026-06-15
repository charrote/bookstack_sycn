import json
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime
from bookstack_sync.models import Book, Chapter, Page, Chunk
from bookstack_sync.sync import SyncEngine
from bookstack_sync.config import Config, BookStackConfig, SyncConfig


@pytest.fixture
def mock_config():
    return Config(
        bookstack=BookStackConfig(
            base_url="http://localhost:6875",
            token_id="test-id",
            token_secret="test-secret",
        ),
        sync=SyncConfig(
            mode="full",
            output_dir="/tmp/test_sync_output",
            chunk_size=512,
            chunk_overlap=64,
            state_file="/tmp/test_sync_state.json",
        ),
    )


@pytest.fixture
def sample_book():
    return Book(
        id=1, name="测试手册", slug="test-manual", description="",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )


@pytest.fixture
def sample_chapter():
    return Chapter(
        id=10, book_id=1, name="第一章", slug="chapter-1",
        description="", priority=1,
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )


@pytest.fixture
def sample_page():
    return Page(
        id=100, book_id=1, chapter_id=10, name="介绍",
        slug="intro", html="<h1>介绍</h1><p>这是内容</p>",
        markdown="# 介绍\n\n这是内容",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )


def test_sync_engine_full_sync(mock_config, sample_book, sample_chapter, sample_page):
    with patch.object(SyncEngine, "_sync_all", return_value=[]) as mock_sync:
        engine = SyncEngine(mock_config)
        result = engine.run_full()
        mock_sync.assert_called_once()
        assert result == []


def test_export_json_format(mock_config):
    engine = SyncEngine(mock_config)
    chunks = [
        Chunk(
            id="chunk-1", book_id=1, chapter_id=10, page_id=100,
            title="介绍", content="# 介绍\n内容",
            url="http://localhost:6875/books/test-manual/chapter-1/intro",
            updated_at="2024-06-01T00:00:00",
            hierarchy=["测试手册", "第一章", "介绍"],
        ),
        Chunk(
            id="chunk-2", book_id=1, chapter_id=None, page_id=101,
            title="概况", content="概况内容",
            url="http://localhost:6875/books/test-manual/overview",
            updated_at="2024-06-01T00:00:00",
            hierarchy=["测试手册", "概况"],
        ),
    ]
    output = engine.export_json(chunks)
    data = json.loads(output)
    assert len(data) == 2
    assert data[0]["id"] == "chunk-1"
    assert data[0]["book_id"] == 1
    assert data[0]["chapter_id"] == 10
    assert data[0]["page_id"] == 100
    assert data[0]["hierarchy"] == ["测试手册", "第一章", "介绍"]
    assert data[1]["chapter_id"] is None


def test_export_json_to_file(mock_config, tmp_path):
    engine = SyncEngine(mock_config)
    output_path = str(tmp_path / "output.json")
    chunks = [
        Chunk(id="c1", book_id=1, chapter_id=None, page_id=1, title="T", content="C",
              url="http://example.com", updated_at="", hierarchy=[])
    ]
    engine.export_json(chunks, output_path=output_path)
    with open(output_path) as f:
        data = json.load(f)
    assert len(data) == 1
    assert data[0]["id"] == "c1"


def test_incremental_sync_skips_unmodified(mock_config):
    engine = SyncEngine(mock_config)
    engine.state.updated_at[100] = "2024-12-01T00:00:00"

    page = Page(
        id=100, book_id=1, chapter_id=None, name="Old",
        slug="old", html="", markdown="old content",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )

    with patch.object(engine.client, "list_books", return_value=[]):
        with patch.object(engine.client, "list_chapters", return_value=[]):
            with patch.object(engine.client, "list_pages", return_value=[]):
                with patch.object(engine.client, "list_chapter_pages", return_value=[]):
                    chunks = engine._sync_all(incremental=True)
                    assert len(chunks) == 0


def test_incremental_sync_processes_new(mock_config):
    engine = SyncEngine(mock_config)
    engine.state.updated_at[100] = "2024-01-01T00:00:00"

    page = Page(
        id=100, book_id=1, chapter_id=None, name="Updated",
        slug="updated", html="", markdown="# New\nContent",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 12, 1),
    )

    book = Book(id=1, name="Book", slug="book", description="",
                created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 12, 1))

    with patch.object(engine.client, "list_books", return_value=[book]):
        with patch.object(engine.client, "list_chapters", return_value=[]):
            with patch.object(engine.client, "list_pages", return_value=[page]):
                with patch.object(engine.client, "list_chapter_pages", return_value=[]):
                    chunks = engine._sync_all(incremental=True)
                    assert len(chunks) > 0
                    assert engine.state.updated_at[100] > "2024-01-01T00:00:00"


def test_chunk_content_includes_hierarchy(mock_config):
    engine = SyncEngine(mock_config)
    page = Page(
        id=1, book_id=1, chapter_id=5, name="PageName",
        slug="page-name", html="", markdown="# H1\nBody text",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )
    other_page = Page(
        id=99, book_id=1, chapter_id=None, name="Uncategorized",
        slug="uncat", html="", markdown="# Uncategorized\nContent",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )
    book = Book(id=1, name="BookName", slug="book-name", description="",
                created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1))
    chapter = Chapter(id=5, book_id=1, name="ChapterName", slug="ch-name",
                      description="", priority=1,
                      created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1))

    with patch.object(engine.client, "list_books", return_value=[book]):
        with patch.object(engine.client, "list_chapters", return_value=[chapter]):
            with patch.object(engine.client, "list_pages", return_value=[other_page]):
                with patch.object(engine.client, "list_chapter_pages", return_value=[page]):
                    chunks = engine._sync_all(incremental=False)
                    assert len(chunks) == 2
                    chapter_page_chunks = [c for c in chunks if c.page_id == 1]
                    assert len(chapter_page_chunks) == 1
                    assert chapter_page_chunks[0].hierarchy == ["BookName", "ChapterName", "PageName"]


def test_empty_page_returns_no_chunks(mock_config):
    engine = SyncEngine(mock_config)
    page = Page(
        id=1, book_id=1, chapter_id=None, name="Empty",
        slug="empty", html="", markdown="",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )
    book = Book(id=1, name="Book", slug="book", description="",
                created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1))

    with patch.object(engine.client, "list_books", return_value=[book]):
        with patch.object(engine.client, "list_chapters", return_value=[]):
            with patch.object(engine.client, "list_pages", return_value=[page]):
                with patch.object(engine.client, "list_chapter_pages", return_value=[]):
                    chunks = engine._sync_all(incremental=False)
                    assert len(chunks) == 0


def test_large_page_is_split(mock_config):
    engine = SyncEngine(mock_config)
    long_content = "# Big Section\n\n" + "word " * 2000 + "\n\n# Second Section\n\n" + "word " * 2000
    page = Page(
        id=1, book_id=1, chapter_id=None, name="Large",
        slug="large", html="", markdown=long_content,
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )
    book = Book(id=1, name="Book", slug="book", description="",
                created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1))

    with patch.object(engine.client, "list_books", return_value=[book]):
        with patch.object(engine.client, "list_chapters", return_value=[]):
            with patch.object(engine.client, "list_pages", return_value=[page]):
                with patch.object(engine.client, "list_chapter_pages", return_value=[]):
                    chunks = engine._sync_all(incremental=False)
                    assert len(chunks) >= 2


def test_markdown_generated_from_html(mock_config):
    engine = SyncEngine(mock_config)
    page = Page(
        id=1, book_id=1, chapter_id=None, name="No MD",
        slug="no-md", html="<h1>Hello</h1><p>World</p>", markdown="",
        created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1),
    )
    book = Book(id=1, name="Book", slug="book", description="",
                created_at=datetime(2024, 1, 1), updated_at=datetime(2024, 6, 1))

    with patch.object(engine.client, "list_books", return_value=[book]):
        with patch.object(engine.client, "list_chapters", return_value=[]):
            with patch.object(engine.client, "list_pages", return_value=[page]):
                with patch.object(engine.client, "list_chapter_pages", return_value=[]):
                    chunks = engine._sync_all(incremental=False)
                    assert len(chunks) >= 1
                    assert "# Hello" in chunks[0].content

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime
from bookstack_sync.client import BookStackClient
from bookstack_sync.config import BookStackConfig


@pytest.fixture
def client():
    config = BookStackConfig(
        base_url="http://localhost:6875",
        token_id="test-id",
        token_secret="test-secret",
    )
    return BookStackClient(config)


def test_client_initialization(client):
    assert client.base_url == "http://localhost:6875"
    assert "Authorization" in client.session.headers
    assert client.session.headers["Authorization"] == "Token test-id:test-secret"


def test_list_books(client):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "data": [
            {"id": 1, "name": "Book1", "slug": "book1", "description": "Desc",
             "created_at": "2024-01-01T00:00:00Z", "updated_at": "2024-06-01T00:00:00Z"},
            {"id": 2, "name": "Book2", "slug": "book2", "description": "",
             "created_at": "2024-01-01T00:00:00Z", "updated_at": "2024-06-01T00:00:00Z"},
        ],
        "total": 2,
    }
    with patch.object(client.session, "get", return_value=mock_resp) as mock_get:
        books = list(client.list_books())
        assert len(books) == 2
        assert books[0].name == "Book1"
        assert books[0].id == 1
        assert books[1].slug == "book2"
        mock_get.assert_called_once()


def test_list_books_pagination(client):
    mock_resp1 = MagicMock()
    mock_resp1.json.return_value = {
        "data": [{"id": 1, "name": "Book1", "slug": "b1", "description": "",
                  "created_at": "2024-01-01T00:00:00Z", "updated_at": "2024-06-01T00:00:00Z"}],
        "links": {"next": "/api/books?offset=1&count=100"},
        "offset": 0, "count": 1,
    }
    mock_resp2 = MagicMock()
    mock_resp2.json.return_value = {
        "data": [{"id": 2, "name": "Book2", "slug": "b2", "description": "",
                  "created_at": "2024-01-01T00:00:00Z", "updated_at": "2024-06-01T00:00:00Z"}],
        "links": {"next": None},
        "offset": 1, "count": 1,
    }
    with patch.object(client.session, "get") as mock_get:
        mock_get.side_effect = [mock_resp1, mock_resp2]
        books = list(client.list_books())
        assert len(books) == 2
        assert mock_get.call_count == 2


def test_get_page(client):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "id": 42, "book_id": 1, "chapter_id": 5,
        "name": "Test Page", "slug": "test-page",
        "html": "<p>Content</p>", "markdown": "Content",
        "created_at": "2024-01-01T00:00:00Z", "updated_at": "2024-06-01T00:00:00Z",
    }
    with patch.object(client.session, "get", return_value=mock_resp) as mock_get:
        page = client.get_page(42)
        assert page.id == 42
        assert page.book_id == 1
        assert page.name == "Test Page"
        assert page.markdown == "Content"
        mock_get.assert_called_once_with(
            "http://localhost:6875/api/pages/42",
            params=None,
        )


def test_list_updated_pages(client):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "data": [
            {"id": 1, "book_id": 1, "chapter_id": None,
             "name": "P1", "slug": "p1",
             "html": "", "markdown": "C1",
             "created_at": "2024-01-01T00:00:00Z", "updated_at": "2024-06-01T00:00:00Z"},
        ],
        "total": 1,
    }
    since = datetime(2024, 5, 1)
    with patch.object(client.session, "get", return_value=mock_resp) as mock_get:
        pages = list(client.list_updated_pages(since))
        assert len(pages) == 1
        assert pages[0].id == 1
        mock_get.assert_called_once()
        called_url = mock_get.call_args[0][0]
        assert "/api/pages" in called_url


def test_parse_datetime_formats(client):
    dt = client._parse_dt("2024-01-01T12:00:00.123Z")
    assert dt == datetime(2024, 1, 1, 12, 0, 0, 123000)

    dt = client._parse_dt("2024-01-01T12:00:00Z")
    assert dt == datetime(2024, 1, 1, 12, 0, 0)

    dt = client._parse_dt(None)
    assert dt is None

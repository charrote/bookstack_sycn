from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Book:
    id: int
    name: str
    slug: str
    description: str
    created_at: datetime
    updated_at: datetime


@dataclass
class Chapter:
    id: int
    book_id: int
    name: str
    slug: str
    description: str
    priority: int
    created_at: datetime
    updated_at: datetime


@dataclass
class Page:
    id: int
    book_id: int
    chapter_id: Optional[int]
    name: str
    slug: str
    html: str
    markdown: str
    created_at: datetime
    updated_at: datetime


@dataclass
class Chunk:
    id: str
    book_id: int
    chapter_id: Optional[int]
    page_id: int
    title: str
    content: str
    url: str
    updated_at: str
    hierarchy: list[str] = field(default_factory=list)


@dataclass
class SyncState:
    updated_at: dict[int, str] = field(default_factory=dict)

from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


class BookBase(BaseModel):
    title: str
    author: str = ""
    description: str = ""
    isbn: str = ""
    publisher: str = ""
    publish_date: str = ""
    language: str = ""
    page_count: int = 0
    rating: float = 0.0


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    description: Optional[str] = None
    isbn: Optional[str] = None
    publisher: Optional[str] = None
    publish_date: Optional[str] = None
    language: Optional[str] = None
    page_count: Optional[int] = None
    rating: Optional[float] = None


class Book(BookBase):
    id: int
    file_path: str = ""
    file_format: str = ""
    file_size: int = 0
    cover_path: str = ""
    source_id: str = ""
    source_name: str = ""
    created_at: datetime
    updated_at: datetime
    tags: list["TagItem"] = []

    model_config = {"from_attributes": True}


class TagBase(BaseModel):
    name: str


class TagItem(TagBase):
    id: int
    model_config = {"from_attributes": True}


class Tag(TagBase):
    id: int
    books: list[Book] = []
    model_config = {"from_attributes": True}


class ReadingProgressBase(BaseModel):
    current_position: int = 0
    total_positions: int = 0
    percentage: float = 0.0


class ReadingProgressCreate(ReadingProgressBase):
    book_id: int


class ReadingProgress(ReadingProgressBase):
    id: int
    book_id: int
    last_read_at: datetime
    model_config = {"from_attributes": True}


class MetadataSearchResult(BaseModel):
    title: str
    author: str = ""
    description: str = ""
    isbn: str = ""
    publisher: str = ""
    publish_date: str = ""
    language: str = ""
    page_count: int = 0
    rating: float = 0.0
    cover_url: str = ""
    source_id: str = ""
    source_name: str = ""
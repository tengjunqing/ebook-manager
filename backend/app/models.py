from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Table, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

book_tags = Table(
    "book_tags",
    Base.metadata,
    Column("book_id", Integer, ForeignKey("books.id"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id"), primary_key=True),
)


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    author = Column(String(200), default="")
    description = Column(Text, default="")
    isbn = Column(String(20), default="", index=True)
    publisher = Column(String(200), default="")
    publish_date = Column(String(20), default="")
    language = Column(String(10), default="")
    page_count = Column(Integer, default=0)
    rating = Column(Float, default=0.0)
    file_path = Column(String(500), default="")
    file_format = Column(String(20), default="")
    file_size = Column(Integer, default=0)
    cover_path = Column(String(500), default="")
    source_id = Column(String(100), default="", comment="OpenLibrary/Google Books ID")
    source_name = Column(String(50), default="", comment="元数据来源")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tags = relationship("Tag", secondary=book_tags, back_populates="books")


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)

    books = relationship("Book", secondary=book_tags, back_populates="tags")


class ReadingProgress(Base):
    __tablename__ = "reading_progress"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), unique=True)
    current_position = Column(Integer, default=0, comment="当前阅读位置（页码或CFI）")
    total_positions = Column(Integer, default=0, comment="总位置数")
    percentage = Column(Float, default=0.0, comment="阅读进度百分比")
    last_read_at = Column(DateTime, default=datetime.utcnow)

    book = relationship("Book")
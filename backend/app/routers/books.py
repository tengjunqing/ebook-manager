import os
import shutil
import logging
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
from app import crud, schemas, models
from app.database import get_db
from app.services.ebook_parser import (
    is_supported_format,
    get_file_format,
    extract_metadata_from_file,
    extract_cover_from_epub,
)
from app.services.metadata_fetcher import search_metadata, fetch_metadata_by_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/books", tags=["books"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
COVER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "covers")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(COVER_DIR, exist_ok=True)

MAX_UPLOAD_SIZE = 100 * 1024 * 1024


@router.get("/", response_model=list[schemas.Book])
def list_books(
    skip: int = 0,
    limit: int = 50,
    keyword: str = "",
    tag: str = "",
    db: Session = Depends(get_db),
):
    if tag:
        return crud.get_books_by_tag(db, tag_name=tag, skip=skip, limit=limit)
    return crud.get_books(db, skip=skip, limit=limit, keyword=keyword)


@router.get("/tags/list", response_model=list[schemas.TagItem])
def list_tags(db: Session = Depends(get_db)):
    return crud.get_all_tags(db)


@router.get("/search/metadata", response_model=list[schemas.MetadataSearchResult])
async def search_metadata_online(
    title: str = "",
    author: str = "",
    isbn: str = "",
):
    if not title and not author and not isbn:
        raise HTTPException(status_code=400, detail="请提供搜索关键词")
    return await search_metadata(title=title, author=author, isbn=isbn)


@router.post("/upload", response_model=schemas.Book)
def upload_book(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名为空")

    if not is_supported_format(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"不支持的格式，支持: {', '.join(sorted(is_supported_format.__globals__['SUPPORTED_FORMATS']))}",
        )

    import uuid

    ext = os.path.splitext(file.filename)[1]
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)

    total_size = 0
    with open(file_path, "wb") as f:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > MAX_UPLOAD_SIZE:
                f.close()
                os.remove(file_path)
                raise HTTPException(status_code=413, detail=f"文件大小超过限制（最大 {MAX_UPLOAD_SIZE // (1024 * 1024)} MB）")
            f.write(chunk)

    file_size = os.path.getsize(file_path)
    file_format = get_file_format(file_path)
    file_metadata = extract_metadata_from_file(file_path)

    cover_filename = ""
    if file_format == "epub":
        cover_filename = extract_cover_from_epub(file_path, COVER_DIR) or ""

    book_data = schemas.BookCreate(
        title=file_metadata.get("title") or os.path.splitext(file.filename)[0],
        author=file_metadata.get("author", ""),
        description=file_metadata.get("description", ""),
        isbn="",
        publisher=file_metadata.get("publisher", ""),
        publish_date=file_metadata.get("publish_date", ""),
        language=file_metadata.get("language", ""),
    )

    db_book = crud.create_book(db, book_data)
    db_book.file_path = unique_name
    db_book.file_format = file_format
    db_book.file_size = file_size
    db_book.cover_path = cover_filename
    db.commit()
    db.refresh(db_book)
    return db_book


@router.post("/metadata/{source}/{source_id}", response_model=schemas.Book)
async def apply_metadata(
    source: str,
    source_id: str,
    book_id: int = Query(..., description="书籍ID"),
    db: Session = Depends(get_db),
):
    result = await fetch_metadata_by_id(source, source_id)
    if not result:
        raise HTTPException(status_code=404, detail="元数据未找到")

    db_book = crud.get_book(db, book_id)
    if not db_book:
        raise HTTPException(status_code=404, detail="书籍未找到")

    update = schemas.BookUpdate(
        title=result.title or None,
        author=result.author or None,
        description=result.description or None,
        isbn=result.isbn or None,
        publisher=result.publisher or None,
        publish_date=result.publish_date or None,
        language=result.language or None,
        page_count=result.page_count or None,
        rating=result.rating or None,
    )
    db_book = crud.update_book(db, book_id, update)
    db_book.source_id = result.source_id
    db_book.source_name = result.source_name
    if result.cover_url:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(result.cover_url)
                if resp.status_code == 200:
                    ext = result.cover_url.rsplit(".", 1)[-1][:4]
                    cover_filename = f"cover_{book_id}.{ext}"
                    with open(os.path.join(COVER_DIR, cover_filename), "wb") as f:
                        f.write(resp.content)
                    db_book.cover_path = cover_filename
        except Exception:
            logger.warning(f"下载封面失败: {result.cover_url}")
    db.commit()
    db.refresh(db_book)
    return db_book


@router.get("/{book_id}", response_model=schemas.Book)
def get_book(book_id: int, db: Session = Depends(get_db)):
    db_book = crud.get_book(db, book_id)
    if not db_book:
        raise HTTPException(status_code=404, detail="书籍未找到")
    return db_book


@router.post("/", response_model=schemas.Book)
def create_book(book: schemas.BookCreate, db: Session = Depends(get_db)):
    return crud.create_book(db, book)


@router.put("/{book_id}", response_model=schemas.Book)
def update_book(book_id: int, book: schemas.BookUpdate, db: Session = Depends(get_db)):
    db_book = crud.update_book(db, book_id, book)
    if not db_book:
        raise HTTPException(status_code=404, detail="书籍未找到")
    return db_book


@router.delete("/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    db_book = crud.get_book(db, book_id)
    if not db_book:
        raise HTTPException(status_code=404, detail="书籍未找到")
    if db_book.file_path:
        full_path = os.path.join(UPLOAD_DIR, db_book.file_path)
        if os.path.exists(full_path):
            os.remove(full_path)
    if db_book.cover_path:
        cover_full = os.path.join(COVER_DIR, db_book.cover_path)
        if os.path.exists(cover_full):
            os.remove(cover_full)
    crud.delete_book(db, book_id)
    return {"message": "已删除"}


@router.post("/{book_id}/tags", response_model=schemas.Book)
def add_tag(book_id: int, tag_name: str, db: Session = Depends(get_db)):
    db_book = crud.add_tag_to_book(db, book_id, tag_name)
    if not db_book:
        raise HTTPException(status_code=404, detail="书籍未找到")
    return db_book


@router.delete("/{book_id}/tags/{tag_name}", response_model=schemas.Book)
def remove_tag(book_id: int, tag_name: str, db: Session = Depends(get_db)):
    db_book = crud.remove_tag_from_book(db, book_id, tag_name)
    if not db_book:
        raise HTTPException(status_code=404, detail="书籍未找到")
    return db_book


@router.get("/{book_id}/download")
def download_book(book_id: int, db: Session = Depends(get_db)):
    db_book = crud.get_book(db, book_id)
    if not db_book or not db_book.file_path:
        raise HTTPException(status_code=404, detail="文件未找到")
    from fastapi.responses import FileResponse

    file_path = os.path.join(UPLOAD_DIR, db_book.file_path)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(file_path, filename=f"{db_book.title}.{db_book.file_format}")
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/reading", tags=["reading"])


@router.get("/progress/{book_id}", response_model=schemas.ReadingProgress)
def get_progress(book_id: int, db: Session = Depends(get_db)):
    progress = crud.get_reading_progress(db, book_id)
    if not progress:
        raise HTTPException(status_code=404, detail="阅读进度未找到")
    return progress


@router.post("/progress", response_model=schemas.ReadingProgress)
def save_progress(progress: schemas.ReadingProgressCreate, db: Session = Depends(get_db)):
    book = crud.get_book(db, progress.book_id)
    if not book:
        raise HTTPException(status_code=404, detail="书籍未找到")
    return crud.upsert_reading_progress(db, progress)
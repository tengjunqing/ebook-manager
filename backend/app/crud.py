from sqlalchemy.orm import Session
from sqlalchemy import or_
from app import models, schemas


def get_book(db: Session, book_id: int):
    return db.query(models.Book).filter(models.Book.id == book_id).first()


def get_books(db: Session, skip: int = 0, limit: int = 100, keyword: str = ""):
    query = db.query(models.Book)
    if keyword:
        query = query.filter(
            or_(
                models.Book.title.contains(keyword),
                models.Book.author.contains(keyword),
                models.Book.isbn.contains(keyword),
            )
        )
    return query.order_by(models.Book.updated_at.desc()).offset(skip).limit(limit).all()


def get_books_by_tag(db: Session, tag_name: str, skip: int = 0, limit: int = 100):
    return (
        db.query(models.Book)
        .join(models.Book.tags)
        .filter(models.Tag.name == tag_name)
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_book(db: Session, book: schemas.BookCreate):
    db_book = models.Book(**book.model_dump())
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


def update_book(db: Session, book_id: int, book: schemas.BookUpdate):
    db_book = get_book(db, book_id)
    if not db_book:
        return None
    update_data = book.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_book, key, value)
    db.commit()
    db.refresh(db_book)
    return db_book


def delete_book(db: Session, book_id: int):
    db_book = get_book(db, book_id)
    if db_book:
        db.query(models.ReadingProgress).filter(
            models.ReadingProgress.book_id == book_id
        ).delete()
        db.delete(db_book)
        db.commit()
    return db_book


def add_tag_to_book(db: Session, book_id: int, tag_name: str):
    db_book = get_book(db, book_id)
    if not db_book:
        return None
    tag = db.query(models.Tag).filter(models.Tag.name == tag_name).first()
    if not tag:
        tag = models.Tag(name=tag_name)
        db.add(tag)
        db.commit()
        db.refresh(tag)
    if tag not in db_book.tags:
        db_book.tags.append(tag)
        db.commit()
        db.refresh(db_book)
    return db_book


def remove_tag_from_book(db: Session, book_id: int, tag_name: str):
    db_book = get_book(db, book_id)
    if not db_book:
        return None
    tag = db.query(models.Tag).filter(models.Tag.name == tag_name).first()
    if tag and tag in db_book.tags:
        db_book.tags.remove(tag)
        db.commit()
        db.refresh(db_book)
    return db_book


def get_all_tags(db: Session):
    return db.query(models.Tag).all()


def get_reading_progress(db: Session, book_id: int):
    return (
        db.query(models.ReadingProgress)
        .filter(models.ReadingProgress.book_id == book_id)
        .first()
    )


def upsert_reading_progress(db: Session, progress: schemas.ReadingProgressCreate):
    db_progress = get_reading_progress(db, progress.book_id)
    if db_progress:
        db_progress.current_position = progress.current_position
        db_progress.total_positions = progress.total_positions
        db_progress.percentage = progress.percentage
    else:
        db_progress = models.ReadingProgress(**progress.model_dump())
        db.add(db_progress)
    db.commit()
    db.refresh(db_progress)
    return db_progress
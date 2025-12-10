"""
FastAPI + SQLite (單一檔案版)
包含：
- DB 連線
- CRUD
- Pydantic Models
- FastAPI 6 個端點
"""

import sqlite3
from typing import Optional, List, Dict

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field


# ============================
# Database Functions
# ============================

def get_db_connection() -> sqlite3.Connection:
    """
    建立 SQLite 連線並啟用 row_factory。
    """
    conn = sqlite3.connect("books.db")
    conn.row_factory = sqlite3.Row
    return conn


def get_all_books(skip: int, limit: int) -> List[Dict]:
    """
    分頁取得所有書籍。
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?",
        (limit, skip)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_book_by_id(book_id: int) -> Optional[Dict]:
    """
    用 ID 取得單一本書。
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM books WHERE id = ?", (book_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def create_book(
    title: str,
    author: str,
    publisher: Optional[str],
    price: int,
    publish_date: Optional[str],
    isbn: Optional[str],
    cover_url: Optional[str]
) -> int:
    """
    新增書籍並回傳 ID。
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO books (title, author, publisher, price, publish_date, isbn, cover_url)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (title, author, publisher, price, publish_date, isbn, cover_url)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def update_book(
    book_id: int,
    title: str,
    author: str,
    publisher: Optional[str],
    price: int,
    publish_date: Optional[str],
    isbn: Optional[str],
    cover_url: Optional[str]
) -> bool:
    """
    更新書籍，成功回傳 True、書不存在回傳 False。
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE books
        SET title=?, author=?, publisher=?, price=?, publish_date=?, isbn=?, cover_url=?
        WHERE id=?
        """,
        (title, author, publisher, price, publish_date, isbn, cover_url, book_id)
    )
    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()
    return updated


def delete_book(book_id: int) -> bool:
    """
    刪除書籍，成功回傳 True。
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


# ============================
# Pydantic Models
# ============================

class BookCreate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    publisher: Optional[str] = None
    price: int = Field(..., gt=0, description="Price must be > 0")
    publish_date: Optional[str] = None
    isbn: Optional[str] = None
    cover_url: Optional[str] = None


class BookResponse(BaseModel):
    id: int
    title: str
    author: str
    publisher: Optional[str]
    price: int
    publish_date: Optional[str]
    isbn: Optional[str]
    cover_url: Optional[str]
    created_at: str


# ============================
# FastAPI App
# ============================

app = FastAPI()


@app.on_event("startup")
def init_db():
    """
    啟動時建立資料表（若不存在）。
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            author TEXT,
            publisher TEXT,
            price INTEGER,
            publish_date TEXT,
            isbn TEXT,
            cover_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


@app.get("/")
def root():
    """API 首頁訊息"""
    return {"message": "AI Books API"}


@app.get("/books", response_model=List[BookResponse])
def list_books(skip: int = 0, limit: int = 10):
    """分頁取得書籍"""
    return get_all_books(skip, limit)


@app.get("/books/{book_id}", response_model=BookResponse)
def get_one_book(book_id: int):
    """取得單一本書"""
    book = get_book_by_id(book_id)
    if not book:
        raise HTTPException(404, "Book not found")
    return book


@app.post("/books", status_code=201, response_model=BookResponse)
def create_new_book(book: BookCreate):
    """新增一本書"""
    new_id = create_book(
        title=book.title,
        author=book.author,
        publisher=book.publisher,
        price=book.price,
        publish_date=book.publish_date,
        isbn=book.isbn,
        cover_url=book.cover_url,
    )
    return get_book_by_id(new_id)


@app.put("/books/{book_id}", response_model=BookResponse)
def update_existing_book(book_id: int, book: BookCreate):
    """完整更新一本書"""
    updated = update_book(
        book_id,
        book.title,
        book.author,
        book.publisher,
        book.price,
        book.publish_date,
        book.isbn,
        book.cover_url,
    )
    if not updated:
        raise HTTPException(404, "Book not found")
    return get_book_by_id(book_id)


@app.delete("/books/{book_id}", status_code=204)
def delete_book_api(book_id: int):
    """刪除一本書"""
    deleted = delete_book(book_id)
    if not deleted:
        raise HTTPException(404, "Book not found")
    return None

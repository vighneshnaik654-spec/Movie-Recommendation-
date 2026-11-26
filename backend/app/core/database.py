import os
import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from app.config import settings

DB_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "cinetail.db")
os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL,
                preferred_genres TEXT DEFAULT '[]',
                preferred_moods TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_favourites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, movie_id),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_watched (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                watched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, movie_id),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                rating REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, movie_id),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
    conn.close()


def db_get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["genres"] = json.loads(d.get("preferred_genres") or "[]")
        d["moods"] = json.loads(d.get("preferred_moods") or "[]")
        return d
    return None


def db_get_user_by_identifier(ident: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ? OR email = ?", (ident, ident.lower()))
    row = cur.fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["genres"] = json.loads(d.get("preferred_genres") or "[]")
        d["moods"] = json.loads(d.get("preferred_moods") or "[]")
        return d
    return None


def db_create_user(username: str, email: str, hashed_pw: str, genres: List[str], moods: List[str]) -> Dict[str, Any]:
    conn = get_connection()
    with conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, email, hashed_password, preferred_genres, preferred_moods) VALUES (?, ?, ?, ?, ?)",
            (username, email.lower(), hashed_pw, json.dumps(genres), json.dumps(moods))
        )
        new_id = cur.lastrowid
    conn.close()
    return db_get_user_by_id(new_id)


def db_update_user_interests(user_id: int, genres: List[str], moods: List[str]):
    conn = get_connection()
    with conn:
        conn.execute(
            "UPDATE users SET preferred_genres = ?, preferred_moods = ? WHERE id = ?",
            (json.dumps(genres), json.dumps(moods), user_id)
        )
    conn.close()


def db_get_favourites(user_id: int) -> List[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT movie_id, added_at FROM user_favourites WHERE user_id = ? ORDER BY added_at DESC", (user_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def db_add_favourite(user_id: int, movie_id: int):
    conn = get_connection()
    with conn:
        conn.execute("INSERT OR IGNORE INTO user_favourites (user_id, movie_id) VALUES (?, ?)", (user_id, movie_id))
    conn.close()


def db_remove_favourite(user_id: int, movie_id: int):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM user_favourites WHERE user_id = ? AND movie_id = ?", (user_id, movie_id))
    conn.close()


def db_get_watched(user_id: int) -> List[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT movie_id, watched_at FROM user_watched WHERE user_id = ? ORDER BY watched_at DESC", (user_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def db_mark_watched(user_id: int, movie_id: int):
    conn = get_connection()
    with conn:
        conn.execute("INSERT OR IGNORE INTO user_watched (user_id, movie_id) VALUES (?, ?)", (user_id, movie_id))
    conn.close()


def db_unmark_watched(user_id: int, movie_id: int):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM user_watched WHERE user_id = ? AND movie_id = ?", (user_id, movie_id))
    conn.close()


def db_get_ratings(user_id: int) -> List[Dict[str, Any]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT movie_id, rating, updated_at FROM user_ratings WHERE user_id = ?", (user_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def db_set_rating(user_id: int, movie_id: int, rating: float):
    conn = get_connection()
    with conn:
        conn.execute("""
            INSERT INTO user_ratings (user_id, movie_id, rating, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, movie_id) DO UPDATE SET rating = excluded.rating, updated_at = CURRENT_TIMESTAMP
        """, (user_id, movie_id, rating))
        conn.execute("INSERT OR IGNORE INTO user_watched (user_id, movie_id) VALUES (?, ?)", (user_id, movie_id))
    conn.close()


def db_delete_rating(user_id: int, movie_id: int):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM user_ratings WHERE user_id = ? AND movie_id = ?", (user_id, movie_id))
    conn.close()

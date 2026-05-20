"""Personal Notes MCP server.

Exposes three tools (add_note, search_notes, delete_note) and one resource
(notes://all) over stdio, backed by a local SQLite file (notes.db) sitting
next to this script.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

DB_PATH = Path(__file__).resolve().parent / "notes.db"

mcp = FastMCP("personal-notes")


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS notes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            title      TEXT NOT NULL,
            body       TEXT NOT NULL,
            tags       TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    return conn


def _row_to_note(row: sqlite3.Row) -> dict:
    tags_csv = row["tags"] or ""
    return {
        "id": row["id"],
        "title": row["title"],
        "body": row["body"],
        "tags": [t for t in tags_csv.split(",") if t],
        "created_at": row["created_at"],
    }


@mcp.tool()
def add_note(title: str, body: str, tags: list[str] | None = None) -> dict:
    """Save a personal note for the user.

    Use this whenever the user wants to remember, jot down, log, capture,
    record, or save something — meeting notes, ideas, todos, snippets,
    bug reports, decisions, anything they say "save this" about.

    Args:
        title: Short one-line title for the note.
        body:  Full text of the note.
        tags:  Optional list of short tag strings for later filtering.

    Returns the stored note (including its new id and created_at timestamp).
    """
    tags_csv = ",".join((tags or []))
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO notes (title, body, tags) VALUES (?, ?, ?)",
            (title, body, tags_csv),
        )
        new_id = cur.lastrowid
        row = conn.execute(
            "SELECT id, title, body, tags, created_at FROM notes WHERE id = ?",
            (new_id,),
        ).fetchone()
    return _row_to_note(row)


@mcp.tool()
def search_notes(query: str) -> list[dict]:
    """Find saved notes by keyword.

    Use this when the user asks what they wrote down, what they noted,
    wants to recall a previous note, or asks "do I have anything about X".
    Performs a case-insensitive substring match against title, body, and tags.
    Pass an empty string to return every note.

    Returns a list of matching notes (newest first).
    """
    pattern = f"%{query}%"
    with _conn() as conn:
        rows = conn.execute(
            """
            SELECT id, title, body, tags, created_at
            FROM notes
            WHERE title LIKE ? OR body LIKE ? OR tags LIKE ?
            ORDER BY id DESC
            """,
            (pattern, pattern, pattern),
        ).fetchall()
    return [_row_to_note(r) for r in rows]


@mcp.tool()
def delete_note(id: int) -> dict:
    """Permanently delete a note by its id.

    Use this when the user explicitly asks to delete, remove, drop, or
    discard a specific note. The id comes from a previous add_note or
    search_notes result.

    Returns {"id": <id>, "deleted": <bool>}.
    """
    with _conn() as conn:
        cur = conn.execute("DELETE FROM notes WHERE id = ?", (id,))
    return {"id": id, "deleted": cur.rowcount > 0}


@mcp.resource("notes://all")
def all_notes() -> str:
    """Every saved note, as a JSON array (newest first)."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT id, title, body, tags, created_at FROM notes ORDER BY id DESC"
        ).fetchall()
    return json.dumps([_row_to_note(r) for r in rows], indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")

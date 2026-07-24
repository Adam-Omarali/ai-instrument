import sqlite3
import json
import numpy as np
from pathlib import Path
from datetime import datetime, timezone


DEFAULT_DB_PATH = Path(__file__).parent.parent.parent.parent / "data" / "presets.db"


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = get_connection(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS plugins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            manufacturer TEXT NOT NULL,
            preview_dir TEXT
        );

        CREATE TABLE IF NOT EXISTS presets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            plugin_id INTEGER NOT NULL REFERENCES plugins(id),
            instrument_type TEXT,
            ogg_path TEXT,
            preset_path TEXT,
            metadata TEXT,
            embedding BLOB,
            embedded_at TIMESTAMP,
            UNIQUE(name, plugin_id)
        );

        CREATE INDEX IF NOT EXISTS idx_presets_plugin_id ON presets(plugin_id);
        CREATE INDEX IF NOT EXISTS idx_presets_instrument_type ON presets(instrument_type);
    """)
    conn.commit()
    return conn


def upsert_plugin(conn: sqlite3.Connection, name: str, manufacturer: str, preview_dir: str | None = None) -> int:
    conn.execute(
        "INSERT INTO plugins (name, manufacturer, preview_dir) VALUES (?, ?, ?) "
        "ON CONFLICT(name) DO UPDATE SET manufacturer=excluded.manufacturer, preview_dir=excluded.preview_dir",
        (name, manufacturer, preview_dir),
    )
    conn.commit()
    row = conn.execute("SELECT id FROM plugins WHERE name = ?", (name,)).fetchone()
    return row["id"]


def upsert_preset(
    conn: sqlite3.Connection,
    name: str,
    plugin_id: int,
    instrument_type: str | None = None,
    ogg_path: str | None = None,
    preset_path: str | None = None,
    metadata: dict | None = None,
    embedding: np.ndarray | None = None,
) -> int:
    embedding_blob = embedding.tobytes() if embedding is not None else None
    metadata_json = json.dumps(metadata) if metadata is not None else None
    now = datetime.now(timezone.utc).isoformat() if embedding is not None else None

    conn.execute(
        """INSERT INTO presets (name, plugin_id, instrument_type, ogg_path, preset_path, metadata, embedding, embedded_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(name, plugin_id) DO UPDATE SET
            instrument_type=excluded.instrument_type, ogg_path=excluded.ogg_path,
            preset_path=excluded.preset_path, metadata=excluded.metadata,
            embedding=excluded.embedding, embedded_at=excluded.embedded_at""",
        (name, plugin_id, instrument_type, ogg_path, preset_path, metadata_json, embedding_blob, now),
    )
    conn.commit()
    row = conn.execute("SELECT id FROM presets WHERE name = ? AND plugin_id = ?", (name, plugin_id)).fetchone()
    return row["id"]


def get_all_embeddings(
    conn: sqlite3.Connection,
    exclude_manufacturers: set[str] | None = None,
) -> tuple[list[int], np.ndarray]:
    """Return (ids, embeddings_matrix) for all presets with embeddings."""
    if exclude_manufacturers:
        placeholders = ",".join("?" for _ in exclude_manufacturers)
        rows = conn.execute(
            "SELECT p.id, p.embedding FROM presets p "
            "JOIN plugins pl ON p.plugin_id = pl.id "
            "WHERE p.embedding IS NOT NULL "
            "AND pl.manufacturer NOT IN (%s)" % placeholders,
            tuple(exclude_manufacturers),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, embedding FROM presets WHERE embedding IS NOT NULL"
        ).fetchall()
    if not rows:
        return [], np.array([])

    ids = [r["id"] for r in rows]
    embeddings = np.array([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
    return ids, embeddings


def get_preset_by_id(conn: sqlite3.Connection, preset_id: int) -> dict | None:
    row = conn.execute(
        """SELECT p.id, p.name, p.instrument_type, p.ogg_path, p.preset_path, p.metadata,
                  pl.name as plugin_name, pl.manufacturer
           FROM presets p JOIN plugins pl ON p.plugin_id = pl.id
           WHERE p.id = ?""",
        (preset_id,),
    ).fetchone()
    if not row:
        return None
    return dict(row)

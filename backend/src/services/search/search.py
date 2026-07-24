"""Semantic search over preset embeddings using CLAP text encoder with keyword boosting."""

import numpy as np
from pathlib import Path

from ..indexer.db import get_connection, get_all_embeddings, get_preset_by_id, DEFAULT_DB_PATH
from ..indexer.embedder import embed_text


# Query keywords that map to instrument_type values for boosting
QUERY_TYPE_MAP = {
    "violin": ["violin", "strings"],
    "viola": ["viola", "strings"],
    "cello": ["cello", "strings"],
    "strings": ["strings", "violin", "viola", "cello"],
    "orchestral strings": ["strings", "violin", "viola", "cello"],
    "trumpet": ["trumpet", "brass"],
    "trombone": ["trombone", "brass"],
    "horn": ["horn", "brass"],
    "french horn": ["horn", "brass"],
    "tuba": ["tuba", "brass"],
    "brass": ["brass", "trumpet", "trombone", "horn", "tuba"],
    "flute": ["flute", "woodwinds"],
    "clarinet": ["clarinet", "woodwinds"],
    "oboe": ["oboe", "woodwinds"],
    "bassoon": ["bassoon", "woodwinds"],
    "woodwind": ["woodwinds", "flute", "clarinet", "oboe", "bassoon"],
    "woodwinds": ["woodwinds", "flute", "clarinet", "oboe", "bassoon"],
    "timpani": ["timpani", "percussion"],
    "percussion": ["percussion", "timpani", "drums", "mallet"],
    "drums": ["drums", "percussion"],
    "harp": ["harp"],
    "piano": ["piano", "keys"],
    "guitar": ["guitar"],
    "organ": ["organ"],
    "bass": ["bass"],
    "pad": ["pad"],
    "lead": ["lead"],
    "synth": ["synth", "lead", "pad"],
    "mallet": ["mallet"],
    "celeste": ["celeste"],
}

TYPE_BOOST = 0.25  # additive boost when instrument_type matches query keyword


def _extract_type_filter(query: str) -> set[str]:
    """Extract instrument types to boost from query keywords."""
    tokens = query.lower().split()
    matched_types = set()

    # Try multi-word matches first (e.g. "french horn"), then single words
    for n in range(min(3, len(tokens)), 0, -1):
        for i in range(len(tokens) - n + 1):
            phrase = " ".join(tokens[i : i + n])
            if phrase in QUERY_TYPE_MAP:
                matched_types.update(QUERY_TYPE_MAP[phrase])

    return matched_types


# Manufacturers excluded from search results (no working UI automation)
EXCLUDED_MANUFACTURERS = {"u-he"}


def search(query: str, db_path: str | Path = DEFAULT_DB_PATH, top_k: int = 5) -> list[dict]:
    """Search presets by natural language query with instrument type boosting.

    Combines CLAP audio-text similarity with keyword-based instrument type boosting.
    """
    conn = get_connection(db_path)

    ids, embeddings = get_all_embeddings(conn, exclude_manufacturers=EXCLUDED_MANUFACTURERS)
    if len(ids) == 0:
        print("No embeddings in database. Run the indexer first.")
        return []

    text_embedding = embed_text(query)

    # Dot product = cosine similarity (embeddings are L2-normalized)
    similarities = embeddings @ text_embedding

    # Keyword boosting: fetch instrument_type for all presets and boost matches
    type_filter = _extract_type_filter(query)
    if type_filter:
        rows = conn.execute(
            "SELECT id, instrument_type FROM presets WHERE embedding IS NOT NULL"
        ).fetchall()
        type_by_id = {r["id"]: r["instrument_type"] for r in rows}

        for i, preset_id in enumerate(ids):
            itype = type_by_id.get(preset_id)
            if itype and itype in type_filter:
                similarities[i] += TYPE_BOOST

    top_indices = np.argsort(similarities)[::-1][:top_k]

    results = []
    for idx in top_indices:
        preset = get_preset_by_id(conn, ids[idx])
        if preset:
            preset["score"] = float(similarities[idx])
            results.append(preset)

    conn.close()
    return results


if __name__ == "__main__":
    import sys

    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "warm analog pad"
    print(f'Searching for: "{query}"\n')

    results = search(query)
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['name']} ({r['plugin_name']})")
        print(f"   Type: {r.get('instrument_type', 'N/A')}")
        print(f"   Score: {r['score']:.4f}")
        print()

"""Parse NKS (.nksf) preset files to extract metadata.

NKSF files are RIFF containers with a NISI chunk containing MessagePack-encoded metadata.
"""

import struct
from pathlib import Path

import msgpack


def parse_nksf(path: str | Path) -> dict | None:
    """Extract metadata from an .nksf file.

    Returns dict with keys: name, types, modes, author, vendor, device_type
    or None if parsing fails.
    """
    path = Path(path)
    if not path.exists():
        return None

    try:
        with open(path, "rb") as f:
            # RIFF header: "RIFF" + 4-byte size + "NIKS"
            header = f.read(12)
            if header[:4] != b"RIFF" or header[8:12] != b"NIKS":
                return None

            # Walk chunks looking for NISI
            while True:
                chunk_header = f.read(8)
                if len(chunk_header) < 8:
                    break

                chunk_id = chunk_header[:4].decode("ascii", errors="replace")
                chunk_size = struct.unpack("<I", chunk_header[4:8])[0]

                if chunk_id == "NISI":
                    data = f.read(chunk_size)
                    # Skip first 4 bytes (version: 01 00 00 00)
                    meta = msgpack.unpackb(data[4:], raw=False)
                    return _extract_fields(meta)

                # Skip chunk (pad to even boundary)
                skip = chunk_size + (chunk_size % 2)
                f.seek(skip, 1)

    except Exception:
        return None

    return None


def _extract_fields(meta: dict) -> dict:
    """Extract relevant fields from raw NKS metadata."""
    types_raw = meta.get("types", [])
    # types is a list of [category, subcategory] pairs
    categories = []
    for t in types_raw:
        if isinstance(t, list) and len(t) >= 1:
            categories.append(t[0])
        elif isinstance(t, str):
            categories.append(t)

    return {
        "name": meta.get("name", ""),
        "types": types_raw,
        "categories": list(set(categories)),
        "modes": meta.get("modes", []),
        "author": meta.get("author", ""),
        "vendor": meta.get("vendor", ""),
        "device_type": meta.get("deviceType", ""),
    }

"""Main indexing pipeline: scan presets, parse metadata, embed audio, store in SQLite."""

import json
from pathlib import Path

from .db import init_db, upsert_plugin, upsert_preset, DEFAULT_DB_PATH
from .nks_parser import parse_nksf
from .embedder import embed_audio_batch


# Map NKS category prefixes to generic instrument types
NKS_TYPE_MAP = {
    "bass": "bass",
    "synth lead": "lead",
    "synth pad": "pad",
    "synth misc": "synth",
    "synth keys": "keys",
    "piano": "piano",
    "piano / keys": "piano",
    "piano/keys": "piano",
    "organ": "organ",
    "guitar": "guitar",
    "drums": "drums",
    "percussion": "percussion",
    "bowed strings": "strings",
    "plucked strings": "strings",
    "strings": "strings",
    "brass": "brass",
    "woodwinds": "woodwinds",
    "flute": "woodwinds",
    "reed instruments": "woodwinds",
    "vocal": "vocal",
    "soundscapes": "soundscape",
    "sound effects": "fx",
    "fx": "fx",
    "mallet": "mallet",
    "mallet instruments": "mallet",
}


# Keywords in preset names that indicate instrument type
NAME_TYPE_KEYWORDS = {
    "violin": "violin", "violins": "violin",
    "viola": "viola", "violas": "viola",
    "cello": "cello", "celli": "cello",
    "bass": "bass", "basses": "bass", "contrabass": "bass",
    "strings": "strings",
    "trumpet": "trumpet", "trumpets": "trumpet",
    "trombone": "trombone", "trombones": "trombone",
    "horn": "horn", "horns": "horn",
    "tuba": "tuba", "cimbasso": "tuba",
    "brass": "brass",
    "flute": "flute", "flutes": "flute", "piccolo": "flute",
    "clarinet": "clarinet", "clarinets": "clarinet",
    "oboe": "oboe", "oboes": "oboe",
    "bassoon": "bassoon", "bassoons": "bassoon", "contrabassoon": "bassoon",
    "woodwinds": "woodwinds", "cor anglais": "woodwinds",
    "timpani": "timpani",
    "percussion": "percussion",
    "harp": "harp",
    "celeste": "celeste",
    "glockenspiel": "mallet", "xylophone": "mallet", "marimba": "mallet",
    "vibraphone": "mallet", "crotales": "mallet", "tubular": "mallet",
    "piano": "piano",
    "guitar": "guitar",
    "organ": "organ",
    "drum": "drums",
}


def _instrument_type_from_name(name: str) -> str | None:
    """Extract instrument type from preset name using keyword matching."""
    # Normalize: replace underscores/hyphens with spaces, lowercase
    normalized = name.lower().replace("_", " ").replace("-", " ")
    tokens = normalized.split()
    for token in tokens:
        if token in NAME_TYPE_KEYWORDS:
            return NAME_TYPE_KEYWORDS[token]
    return None


def _nks_category_to_instrument_type(categories: list[str]) -> str | None:
    """Map NKS categories to a generic instrument type."""
    for cat in categories:
        key = cat.lower().strip()
        if key in NKS_TYPE_MAP:
            return NKS_TYPE_MAP[key]
        # Try prefix match
        for prefix, itype in NKS_TYPE_MAP.items():
            if key.startswith(prefix):
                return itype
    return None


def _arturia_config(plugin_name: str) -> dict:
    return {
        "manufacturer": "Arturia",
        "preset_dir": f"/Library/Arturia/{plugin_name}/Third Party/Native Instruments/presets",
        "preview_subdir": ".previews",
        "preset_ext": ".nksf",
    }


PLUGIN_CONFIGS = {
    "Massive X": {
        "manufacturer": "Native Instruments",
        "preset_dir": "/Library/Application Support/Native Instruments/Massive X/Presets",
        "preview_subdir": ".previews",
        "preset_ext": ".nksf",
    },
    # Arturia
    "CS-80 V4": _arturia_config("CS-80 V4"),
    "DX7 V": _arturia_config("DX7 V"),
    "Jun-6 V": _arturia_config("Jun-6 V"),
    "Prophet-5 V": _arturia_config("Prophet-5 V"),
    "Piano V3": _arturia_config("Piano V3"),
    "Mellotron V": _arturia_config("Mellotron V"),
    "Buchla Easel V": _arturia_config("Buchla Easel V"),
    "Augmented STRINGS": _arturia_config("Augmented STRINGS"),
    "Jup-8 V4": _arturia_config("Jup-8 V4"),
    "CZ V": _arturia_config("CZ V"),
    "Augmented VOICES": _arturia_config("Augmented VOICES"),
    "Synthi V": _arturia_config("Synthi V"),
    "Vocoder V": _arturia_config("Vocoder V"),
    "Emulator II V": _arturia_config("Emulator II V"),
    "Prophet-VS V": _arturia_config("Prophet-VS V"),
    "KORG MS-20 V": _arturia_config("KORG MS-20 V"),
    "SQ80 V": _arturia_config("SQ80 V"),
    "Synclavier V": _arturia_config("Synclavier V"),
    "OP-Xa V": _arturia_config("OP-Xa V"),
    # u-he
    "Zebra2": {
        "manufacturer": "u-he",
        "preset_dir": "/Library/Application Support/u-he/Zebra2/NKS/Zebra2",
        "preview_subdir": ".previews",
        "preset_ext": ".nksf",
    },
    "Podolski": {
        "manufacturer": "u-he",
        "preset_dir": "/Library/Application Support/u-he/Podolski/NKS/Podolski",
        "preview_subdir": ".previews",
        "preset_ext": ".nksf",
    },
    "BBC Symphony Orchestra": {
        "manufacturer": "Spitfire Audio",
        "preset_dir": "/Users/adamomarali/Spitfire/Spitfire Audio - BBC Symphony Orchestra/NKS",
        "preview_subdir": ".previews",
        "preset_ext": ".nksf",
    },
    # User samples (audio files, not plugin presets)
    "User Samples": {
        "manufacturer": "User Library",
        "type": "samples",
        "sample_dirs": [
            "/Users/adamomarali/Music/Ableton/User Library/Samples/Adam KIT 1",
            "/Users/adamomarali/Music/Ableton/User Library/Samples/All Rio Leyva's Drums",
            "/Users/adamomarali/Music/Ableton/User Library/Samples/THE KOUNT'S SYNTH LIBRARY",
            "/Users/adamomarali/Music/Ableton/User Library/Samples/KOUNT ONE SHOTS",
            "/Users/adamomarali/Music/Ableton/User Library/Samples/Imported",
        ],
    },
}


# Folder keywords → instrument type for audio samples
FOLDER_TYPE_MAP = {
    "kicks": "kick", "kick": "kick",
    "snares": "snare", "snare": "snare", "rim": "snare",
    "hi hats": "hihat", "hihats": "hihat", "hats": "hihat", "hat": "hihat",
    "open hats": "hihat", "closed hats": "hihat",
    "claps": "clap", "clap": "clap",
    "808s": "808", "808": "808",
    "percs": "percussion", "percussion": "percussion", "perc": "percussion",
    "crashes": "crash", "crash": "crash",
    "fx": "fx", "effects": "fx",
    "bass": "bass",
    "synth": "synth", "chords": "synth", "synth loops": "synth",
    "one-shot": "one-shot", "one shot": "one-shot", "one-shot synths": "synth",
    "vocals": "vocal", "vocal": "vocal", "vox": "vocal",
    "loops": "loop", "loop": "loop",
    "risers": "fx", "impacts": "fx", "downlifters": "fx",
    "tom": "tom", "toms": "tom",
    "shaker": "percussion", "tambourine": "percussion",
    "cymbal": "crash", "cymbals": "crash", "ride": "crash",
}


def _type_from_folder_path(file_path: str) -> str | None:
    """Derive instrument type from folder names in the file path."""
    parts = Path(file_path).parts
    # Walk from innermost folder outward
    for part in reversed(parts):
        key = part.lower().strip()
        if key in FOLDER_TYPE_MAP:
            return FOLDER_TYPE_MAP[key]
    return None


def scan_sample_dir(sample_dir: str) -> list[dict]:
    """Recursively scan a directory for WAV/MP3 audio samples."""
    root = Path(sample_dir)
    if not root.exists():
        print(f"  Sample dir not found: {root}")
        return []

    results = []
    for audio_file in sorted(root.rglob("*")):
        if audio_file.suffix.lower() not in (".wav", ".mp3", ".aif", ".aiff"):
            continue
        if audio_file.name.startswith("."):
            continue

        preset_name = audio_file.stem
        file_str = str(audio_file)

        results.append({
            "preset_name": preset_name,
            "ogg_path": file_str,
            "preset_path": file_str,
            "instrument_type": _type_from_folder_path(file_str),
            "metadata": None,
        })

    return results


def scan_plugin(preset_dir: str, preview_subdir: str, preset_ext: str) -> list[dict]:
    """Scan a plugin's preset directory and match OGG previews to preset files."""
    preset_path = Path(preset_dir)
    preview_path = preset_path / preview_subdir

    if not preview_path.exists():
        print(f"  Preview dir not found: {preview_path}")
        return []

    results = []
    for ogg in sorted(preview_path.glob(f"*{preset_ext}.ogg")):
        preset_name = ogg.stem.replace(preset_ext, "")
        nksf_path = preset_path / f"{preset_name}{preset_ext}"

        results.append({
            "preset_name": preset_name,
            "ogg_path": str(ogg),
            "preset_path": str(nksf_path) if nksf_path.exists() else None,
        })

    return results


def index_plugin(conn, plugin_name: str, config: dict) -> int:
    """Index a single plugin or sample library."""
    print(f"\nIndexing {plugin_name}...")

    is_samples = config.get("type") == "samples"

    if is_samples:
        plugin_id = upsert_plugin(conn, plugin_name, config["manufacturer"])
        presets = []
        for sample_dir in config["sample_dirs"]:
            presets.extend(scan_sample_dir(sample_dir))
    else:
        preview_dir = str(Path(config["preset_dir"]) / config["preview_subdir"])
        plugin_id = upsert_plugin(conn, plugin_name, config["manufacturer"], preview_dir)
        presets = scan_plugin(config["preset_dir"], config["preview_subdir"], config["preset_ext"])

    print(f"  Found {len(presets)} {'samples' if is_samples else 'presets'} with audio")

    if not presets:
        return 0

    # For NKS presets, parse metadata
    if not is_samples:
        for p in presets:
            meta = None
            if p["preset_path"]:
                meta = parse_nksf(p["preset_path"])

            if meta:
                p["instrument_type"] = _nks_category_to_instrument_type(meta.get("categories", []))
                p["metadata"] = {
                    "version": 1,
                    "source": "nks",
                    "author": meta.get("author", ""),
                    "categories": meta.get("categories", []),
                    "types_raw": meta.get("types", []),
                    "modes": meta.get("modes", []),
                    "vendor": meta.get("vendor", ""),
                }
            else:
                p["instrument_type"] = _instrument_type_from_name(p["preset_name"])
                p["metadata"] = None

    # Batch embed audio
    audio_paths = [p["ogg_path"] for p in presets]
    print(f"  Embedding {len(audio_paths)} audio files...")
    embeddings = embed_audio_batch(audio_paths)

    # Store in DB
    for i, p in enumerate(presets):
        upsert_preset(
            conn,
            name=p["preset_name"],
            plugin_id=plugin_id,
            instrument_type=p.get("instrument_type"),
            ogg_path=p["ogg_path"],
            preset_path=p.get("preset_path"),
            metadata=p.get("metadata"),
            embedding=embeddings[i],
        )

    print(f"  Stored {len(presets)} in database")
    return len(presets)


def run_index(db_path: str | Path = DEFAULT_DB_PATH, plugins: list[str] | None = None):
    """Run the full indexing pipeline."""
    conn = init_db(db_path)
    total = 0

    configs = PLUGIN_CONFIGS
    if plugins:
        configs = {k: v for k, v in configs.items() if k in plugins}

    for plugin_name, config in configs.items():
        count = index_plugin(conn, plugin_name, config)
        total += count

    print(f"\nDone! Indexed {total} presets total.")
    conn.close()


if __name__ == "__main__":
    run_index()

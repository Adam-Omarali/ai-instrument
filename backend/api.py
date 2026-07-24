"""FastAPI server for sound search, audio preview, and Ableton loading."""

import time
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from src.services.search.search import search
from src.services.indexer.db import get_connection, get_preset_by_id
from test_connection import send_command


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Preload CLAP model at startup
    print("Preloading CLAP model...")
    from src.services.indexer.embedder import _load_model
    _load_model()
    print("API ready.")
    yield


app = FastAPI(title="Sonic Sound Search", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/search")
def search_presets(q: str = Query(..., min_length=1), top_k: int = Query(10, ge=1, le=50)):
    results = search(q, top_k=top_k)
    return {
        "query": q,
        "results": [
            {
                "id": r["id"],
                "name": r["name"],
                "plugin_name": r["plugin_name"],
                "manufacturer": r["manufacturer"],
                "instrument_type": r.get("instrument_type"),
                "score": round(r["score"], 4),
                "has_preview": r.get("ogg_path") is not None,
            }
            for r in results
        ],
    }


@app.get("/preview/{preset_id}")
def preview_audio(preset_id: int):
    conn = get_connection()
    preset = get_preset_by_id(conn, preset_id)
    conn.close()

    if not preset:
        raise HTTPException(404, "Preset not found")

    audio_path = preset.get("ogg_path")
    if not audio_path or not Path(audio_path).exists():
        raise HTTPException(404, "Audio preview not available")

    ext = Path(audio_path).suffix.lower()
    mime_types = {".ogg": "audio/ogg", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".aif": "audio/aiff", ".aiff": "audio/aiff"}
    media_type = mime_types.get(ext, "audio/ogg")

    return FileResponse(audio_path, media_type=media_type)


@app.post("/load/{preset_id}")
def load_preset(preset_id: int):
    conn = get_connection()
    preset = get_preset_by_id(conn, preset_id)
    conn.close()

    if not preset:
        raise HTTPException(404, "Preset not found")

    plugin_name = preset["plugin_name"]
    preset_name = preset["name"]
    is_sample = plugin_name == "User Samples"
    is_arturia = preset["manufacturer"] == "Arturia"

    # Route all Arturia presets through Analog Lab V
    if is_arturia:
        plugin_name = "Analog Lab V"

    try:
        if is_sample:
            # Load sample into Ableton's Simpler via browser search
            resp = send_command(
                {"type": "load_sample", "params": {"query": preset_name}},
                timeout=60.0,
            )
        else:
            # Load plugin instrument
            resp = send_command(
                {"type": "load_plugin", "params": {"query": plugin_name}},
                timeout=60.0,
            )
    except Exception as e:
        raise HTTPException(503, f"Cannot connect to Ableton: {e}")

    if resp.get("status") != "success":
        raise HTTPException(500, f"Failed to load: {resp.get('message')}")

    if is_sample:
        # Sample loaded directly into Simpler — no UI automation needed
        time.sleep(0.5)
        from src.services.ui_automation import screen
        screen.activate_app("Google Chrome")
        return {
            "status": "success",
            "plugin": "Simpler",
            "preset": preset_name,
            "message": f"Loaded sample '{preset_name}' into Simpler",
        }

    # For plugin presets: wait for UI to initialize, then load preset via screen automation
    time.sleep(6)

    from src.services.ui_automation import screen, get_plugin_automator

    screen.activate_app("Ableton Live 11 Suite")
    time.sleep(2)

    automator = get_plugin_automator(plugin_name)
    success = automator.load_preset(preset_name)

    # Switch back to browser
    time.sleep(0.5)
    screen.activate_app("Google Chrome")

    return {
        "status": "success" if success else "error",
        "plugin": plugin_name,
        "preset": preset_name,
        "message": f"Loaded {preset_name} on {plugin_name}" if success else "Failed to load preset via UI automation",
    }

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Instrument is a system that lets users describe sounds in natural language and load them into Ableton Live. The end goal: index all preset sounds across all plugins with audio embeddings, enable semantic search ("warm analog pad"), and programmatically load matching presets into Ableton.

## Architecture

**Ableton Remote Script** (`sonic_ableton_script/`) — Python 3.7 (Ableton's embedded interpreter). Runs inside Ableton Live as a Control Surface. Starts a TCP socket server on `localhost:9877` that accepts JSON commands. Entry point: `create_instance(c_instance)` in `__init__.py`. Mutating operations (load_plugin, create_track) must be scheduled on the main thread via `script.schedule()` — calling them from socket threads crashes Ableton.

**Backend** (`backend/`) — Python 3.12+. External service layer. `src/services/daw/daw_interface.py` is the abstract DAW base; `ableton_daw.py` is the concrete implementation. `test_connection.py` for testing socket commands.

**UI Mock** (`ui-mock/`) — Frontend visual prototype.

**Docs** (`docs/`) — `preset-indexing.md` contains the full preset audit, audio preview status per plugin, and indexing strategy.

## Socket Commands (port 9877)

Protocol: JSON over TCP. Send `{"type": "<command>", "params": {}}`, receive `{"status": "success"|"error", "result": {...}}`.

| Command | Params | Description |
|---|---|---|
| `list_instruments` | — | List Ableton stock instruments |
| `list_plugins` | — | List all AUv2/VST/VST3 plugins |
| `load_plugin` | `query` | Find plugin by name, create MIDI track, load it |
| `browse_path` | `path` (dot-separated) | Walk browser tree, e.g. `plugins.AUv2.Native Instruments` |
| `inspect_device` | `track_index`, `device_index` | Get device parameters, name, class |
| `inspect_browser` | — | Full browser object dump (debug) |
| `create_midi_track` | `index` | Create MIDI track |
| `create_audio_track` | `index` | Create audio track |

## Target Instruments

Arturia (33 synths), Cradle (The Prince), Native Instruments (Komplete Kontrol, Kontakt, Massive X, Super 8), Spectrasonics (Omnisphere), Spitfire Audio (LABS, BBC SO), u-he (Podolski, Zebra2), Vital.

See `docs/preset-indexing.md` for the full audit of preset files and audio previews per instrument.

## Critical Constraints

- **`sonic_ableton_script/` must be Python 3.7 compatible.** Ableton Live 11 uses Python 3.7. No PEP 585 type hints (`list[dict]`), no walrus operator, no f-string `=` debugging.
- **Mutating Live API calls must run on the main thread.** Use `self._script.schedule(fn)` in server.py — it queues work for `update_display()` which runs on Ableton's main thread.
- After editing `sonic_ableton_script/`, deploy and restart Ableton:
  ```bash
  ./deploy.sh
  ```

## Commands

```bash
# Deploy script to Ableton and restart (copies files + quits + reopens Ableton)
./deploy.sh

# Install backend dependencies
cd backend && poetry install

# Test socket connection
cd backend && python test_connection.py

# Load a plugin
cd backend && python test_connection.py --load "Massive X"
```

## Environment

Requires `.env` with: `SAMPLES_CSV`, `SAMPLES_DIR`, `HF_TOKEN`, `GEMINI_API_KEY`.

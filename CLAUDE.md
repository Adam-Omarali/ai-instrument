# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Instrument is a system that lets users describe sounds in natural language and load them into Ableton Live. It has two runtime layers that communicate over a TCP socket.

## Architecture

**Ableton Remote Script** (`sonic_ableton_script/`) — Python 3.7 (Ableton's embedded interpreter). Runs inside Ableton Live as a Control Surface. Starts a TCP socket server on `localhost:9877` that accepts JSON commands (`list_instruments`, `create_midi_track`, `create_audio_track`). Entry point: `create_instance(c_instance)` in `__init__.py`.

**Backend** (`backend/`) — Python 3.12+. External service layer. `src/services/daw/daw_interface.py` is the abstract DAW base; `ableton_daw.py` is the concrete implementation that connects to the remote script's socket. Designed for extensibility to other DAWs.

**UI Mock** (`ui-mock/`) — Frontend visual prototype (React + Vite + Tailwind).

**Communication protocol**: JSON over TCP. Send `{"type": "<command>", "params": {}}`, receive `{"status": "success"|"error", "result": {...}}`.

## Critical Constraints

- **`sonic_ableton_script/` must be Python 3.7 compatible.** Ableton Live 11 uses Python 3.7 internally. No PEP 585 type hints (`list[dict]`), no walrus operator, no f-string `=` debugging. Remove type annotations from function signatures if they use generics.
- After editing files in `sonic_ableton_script/`, copy the folder to Ableton's Remote Scripts directory and restart Ableton to test:
  ```
  cp -r sonic_ableton_script/ "/Users/adamomarali/Music/Ableton/User Library/Remote Scripts/sonic_ableton_script/"
  ```

## Commands

```bash
# Install backend dependencies
cd backend && poetry install

# Test Ableton socket connection (Ableton must be running with the script enabled)
cd backend && python test_connection.py
```

## Environment

Requires `.env` with: `SAMPLES_CSV`, `SAMPLES_DIR`, `HF_TOKEN`, `GEMINI_API_KEY`.

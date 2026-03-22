# Preset Indexing & Sound Search

## Goal

Build a system that:
1. **Indexes all preset sounds** across all instruments with audio embeddings for semantic search
2. **Loads any preset into Ableton programmatically** via the sonic_ableton_script socket server

## Target Instruments

| Manufacturer | Instruments |
|---|---|
| Arturia | Analog Lab V, ARP 2600 V3, Augmented STRINGS, Augmented VOICES, B-3 V2, Buchla Easel V, Clavinet V, CMI V, CS-80 V4, CZ V, DX7 V, Emulator II V, Farfisa V, Jun-6 V, Jup-8 V4, KORG MS-20 V, Matrix-12 V2, Mellotron V, Mini V3, Modular V3, OP-Xa V, Piano V3, Prophet-5 V, Prophet-VS V, SEM V2, Solina V2, SQ80 V, Stage-73 V2, Synclavier V, Synthi V, Vocoder V, VOX Continental V2, Wurli V2 |
| Cradle | The Prince |
| Native Instruments | Komplete Kontrol, Kontakt, Massive X, Super 8 |
| Spectrasonics | Omnisphere |
| Spitfire Audio | LABS, BBC Symphony Orchestra |
| u-he | Podolski, Zebra2 |
| Vital Audio | Vital |

## Audio Preview Status Per Instrument

### Ready — OGG previews on disk

These instruments use the NKS standard and have `.ogg` audio preview files in `.previews/` folders.

**Native Instruments**
- **Massive X** — 65 presets, 60 previews
  - Presets: `/Library/Application Support/Native Instruments/Massive X/Presets/*.nksf`
  - Previews: `/Library/Application Support/Native Instruments/Massive X/Presets/.previews/*.nksf.ogg`
- **Super 8** — 561 presets, 561 previews
  - Presets: `/Library/Application Support/Native Instruments/Super 8 R2/Presets/*.nksf`
  - Previews: `/Library/Application Support/Native Instruments/Super 8 R2/Presets/.previews/*.nksf.ogg`
- **Kontakt** — 1,360 presets, 317 WAV files (partial coverage, WAV not OGG)
  - Path: `/Library/Application Support/Native Instruments/Kontakt/`

**Arturia (25 of 33 instruments have previews)**
- Pattern: `/Library/Arturia/{plugin}/Third Party/Native Instruments/presets/.previews/*.nksf.ogg`
- Total: 9,952 NKS presets, 6,719 OGG previews

| Instrument | Presets | Previews | Has Audio |
|---|---|---|---|
| Augmented STRINGS | 301 | 301 | YES |
| Augmented VOICES | 301 | 310 | YES |
| B-3 V2 | 50 | 50 | YES |
| Buchla Easel V | 255 | 255 | YES |
| Clavinet V | 74 | 74 | YES |
| CMI V | 361 | 722 | YES |
| CS-80 V4 | 201 | 201 | YES |
| CZ V | 451 | 451 | YES |
| DX7 V | 431 | 431 | YES |
| Emulator II V | 250 | 250 | YES |
| Jun-6 V | 185 | 185 | YES |
| Jup-8 V4 | 319 | 319 | YES |
| KORG MS-20 V | 209 | 209 | YES |
| Mellotron V | 61 | 61 | YES |
| OP-Xa V | 418 | 419 | YES |
| Piano V3 | 76 | 76 | YES |
| Prophet-5 V | 121 | 121 | YES |
| Prophet-VS V | 220 | 221 | YES |
| SQ80 V | 200 | 200 | YES |
| Stage-73 V2 | 65 | 65 | YES |
| Synclavier V | 639 | 639 | YES |
| Synthi V | 296 | 296 | YES |
| Vocoder V | 252 | 252 | YES |
| ARP 2600 V3 | 535 | 0 | NO |
| Farfisa V | 150 | 0 | NO |
| Matrix-12 V2 | 411 | 0 | NO |
| Mini V3 | 465 | 0 | NO |
| Modular V3 | 490 | 0 | NO |
| SEM V2 | 496 | 0 | NO |
| Solina V2 | 147 | 0 | NO |
| VOX Continental V2 | 191 | 0 | NO |
| Wurli V2 | 193 | 0 | NO |

**u-he**
- **Zebra2** — 628 native (.h2p) + 551 NKS presets, 551 previews
  - NKS path: `/Library/Application Support/u-he/Zebra2/NKS/Zebra2/.previews/*.nksf.ogg`
  - Native path: `/Library/Audio/Presets/u-he/Zebra2/*.h2p`
- **Podolski** — 355 native (.h2p) + 332 NKS presets, 332 previews
  - NKS path: `/Library/Application Support/u-he/Podolski/NKS/Podolski/.previews/*.nksf.ogg`

### Needs Investigation — Next conversation

These instruments need filesystem exploration to determine how presets and audio data are stored.

- **Komplete Kontrol** — NI's meta-host. May index all NKS presets centrally. Check `/Library/Application Support/Native Instruments/Komplete Kontrol/` for a master database.
- **Omnisphere** — Spectrasonics uses a proprietary format. Presets likely in `/Library/Application Support/Spectrasonics/` or similar. This is a high-priority target — large sound library.
- **LABS / BBC Symphony Orchestra** — Spitfire uses its own download manager and sample format. Check `~/Music/Spitfire Audio/` and `/Library/Application Support/Spitfire Audio/`.
- **Cradle - The Prince** — Small plugin, check `/Library/Application Support/Cradle/` and `~/Music/Cradle/`.
- **Vital** — 43 `.vital` preset files in `~/Music/Vital/`. No audio previews. Would need batch-render approach.
- **Arturia instruments without previews** (ARP 2600, Farfisa, Matrix-12, Mini V3, Modular V3, SEM V2, Solina, VOX, Wurli) — would need batch-render.

### No Audio Previews — Will Need Batch Rendering

For instruments with no OGG previews on disk, the approach is:
1. Load plugin into Ableton via `load_plugin` socket command
2. Load each preset (mechanism TBD per plugin)
3. Play a MIDI note (e.g. C3, velocity 100)
4. Record ~3 seconds of audio output
5. Save as WAV, then embed

## Preset Loading Strategy

### Working now
- `load_plugin` command loads any plugin onto a new MIDI track via Ableton browser
- Uses main-thread scheduling to avoid crashes

### To implement
- **NKS presets**: Load via Komplete Kontrol as host instrument, which can load any `.nksf` by path
- **Arturia presets**: Investigate if Arturia plugins respond to preset changes via Ableton device parameters or filesystem preset swapping
- **Omnisphere**: Investigate Omnisphere's preset loading mechanism (likely MIDI program change or internal DB)
- **Spitfire**: Investigate articulation/preset system
- **Vital**: `.vital` files may be loadable by placing in the right directory
- **u-he**: `.h2p` files can potentially be loaded by filename via the plugin

## Architecture

```
backend/
  src/
    services/
      indexer/          # Scan preset dirs, extract audio, build embeddings
      search/           # Query embeddings for "warm pad", "gritty bass" etc.
      daw/              # Existing Ableton socket client
        ableton_daw.py
        daw_interface.py

sonic_ableton_script/   # Ableton remote script (Python 3.7)
  server.py             # Socket server with load_plugin, list_plugins etc.
  browser.py            # Browser traversal, plugin loading
  debug.py              # Inspection utilities
```

## Summary

~9,500 audio previews are ready to index right now across NI, Arturia, and u-he. The remaining instruments (Omnisphere, Spitfire, Vital, Cradle, and 9 older Arturia synths) need investigation or batch rendering. Omnisphere is the highest-priority unknown given its massive sound library.

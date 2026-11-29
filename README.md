# ⚡ OpenDeck

Free, open-source, cross-platform **PC Remote Control & Telemetry Suite** for **Linux**, **Windows 11**, **Android**, **iOS**, and **Web**.

## Features
- **Power & Stealth Mode:** Instant mute + minimize + lock screen, remote unlock, monitor DPMS off/on, Turbo/Eco power profiles, and auto-shutdown sleep timers.
- **Dynamic Fan Curves & Optional RGB:** Custom temperature-to-fan-speed curves (`liquidctl` / `OpenRGB`) with an optional 1-click RGB module installer.
- **Live Screen & Remote Input:** Real-time desktop snapshots, mouse clicks, and remote keyboard typing.
- **Audio, TTS & Two-Way Sync:** Volume slider, mute, media controls, text-to-speech, bidirectional clipboard sync, and Find/Ring My Phone.

## Quick Start (PC Host)
```bash
python -m venv .venv
.venv/bin/pip install fastapi uvicorn psutil pillow pyperclip qrcode python-multipart
.venv/bin/python pc-agent/server.py
```
Open `http://localhost:9000` on your PC or `http://<YOUR-PC-IP>:9000/app/` on your phone.

## License
MIT License — free and open-source forever.

# sweep

A premium Android TV-inspired web experience for Samsung Tizen TV browsers. **sweep is a website, not a replacement for the TV firmware.**

## Stack
- FastAPI backend serving the TV interface and phone remote
- HTML, CSS and vanilla JavaScript frontend (no build step)
- WebSockets for live phone-to-TV remote events
- Optional PostgreSQL persistence through `DATABASE_URL`
- Render Web Service deployment

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Open `http://localhost:8000` for the TV interface and `http://localhost:8000/remote` on your phone.

## Deploy to Render
1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and select this repository (or create a Python web service manually).
3. Render reads `render.yaml`. The web service starts with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
4. Open the deployed service URL on the TV browser. Open the same URL plus `/remote` on your phone.
5. Pair the phone using the six-digit code shown in the TV's Remote panel.

## What works in a browser
- Full-screen launcher, app cards, search, favourites and category navigation
- TV remote navigation using arrow keys, Enter, Escape and media keys where exposed by the browser
- Phone remote with directional pad, touchpad pointer, text input and WebSocket commands
- Quick panel, settings, themes, clock and screensaver
- Installable web shortcuts (URLs) and user-managed app entries

## Browser/platform limits
A website cannot replace Tizen, install native Android APKs, access protected system settings, or guarantee control of TV hardware volume/brightness. Streaming services may restrict playback in the TV browser. The remote can only control the sweep website and browser-exposed capabilities.

## Environment
- `PORT`: supplied by Render
- `DATABASE_URL`: optional PostgreSQL URL; when set, sweep stores app catalogue, settings and favourites in PostgreSQL. Without it, a local SQLite database is used for development.

## Project structure
```
app/
  main.py             FastAPI routes and WebSocket remote
  storage.py          SQLite/PostgreSQL persistence
  static/
    index.html        TV launcher
    remote.html       Phone remote
    css/sweep.css     TV-first design system
    js/tv.js          Launcher and remote event handling
    js/remote.js      Phone controller
```

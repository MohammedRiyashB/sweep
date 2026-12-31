import asyncio
import secrets
import string
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl
from . import storage

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
app = FastAPI(title="sweep", version="1.0.0", description="TV-first web experience")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
storage.init_db()

class AppInput(BaseModel):
    app_id: str
    title: str
    url: HttpUrl
    category: str = "Apps"
    icon: str = "✦"
    description: str = ""

class SettingInput(BaseModel):
    key: str
    value: str

class Hub:
    def __init__(self):
        self.tv: Optional[WebSocket] = None
        self.remotes: dict[WebSocket, str] = {}
        self.pin = self.new_pin()
        self.lock = asyncio.Lock()

    @staticmethod
    def new_pin():
        return "".join(secrets.choice(string.digits) for _ in range(6))

    async def send_tv(self, payload):
        if self.tv:
            try:
                await self.tv.send_json(payload)
            except Exception:
                self.tv = None

hub = Hub()

@app.get("/")
async def home():
    return FileResponse(STATIC / "index.html")

@app.get("/remote")
async def remote():
    return FileResponse(STATIC / "remote.html")

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "sweep"}

@app.get("/api/state")
async def state():
    return storage.get_state()

@app.post("/api/apps")
async def create_app(data: AppInput):
    storage.add_app(data.model_dump() | {"url": str(data.url)})
    return {"ok": True}

@app.delete("/api/apps/{app_id}")
async def delete_app(app_id: str):
    storage.remove_app(app_id)
    return {"ok": True}

@app.post("/api/favourites/{app_id}")
async def favourite(app_id: str):
    state = storage.get_state()
    active = app_id not in state["favourites"]
    storage.set_favourite(app_id, active)
    return {"active": active}

@app.post("/api/settings")
async def setting(data: SettingInput):
    storage.save_setting(data.key, data.value)
    return {"ok": True}

@app.get("/api/pair")
async def pair_info():
    return {"pin": hub.pin, "paired": len(hub.remotes)}

@app.websocket("/ws/tv")
async def tv_socket(ws: WebSocket):
    await ws.accept()
    hub.tv = ws
    await ws.send_json({"type": "connected", "pin": hub.pin})
    try:
        while True:
            msg = await ws.receive_json()
            if msg.get("type") == "new_pin":
                hub.pin = hub.new_pin()
                await ws.send_json({"type": "pin", "pin": hub.pin})
    except WebSocketDisconnect:
        if hub.tv is ws:
            hub.tv = None

@app.websocket("/ws/remote")
async def remote_socket(ws: WebSocket):
    await ws.accept()
    try:
        first = await asyncio.wait_for(ws.receive_json(), timeout=20)
        if first.get("type") != "pair" or first.get("pin") != hub.pin:
            await ws.send_json({"type": "error", "message": "Incorrect pairing code"})
            await ws.close(code=1008)
            return
        hub.remotes[ws] = "phone"
        await ws.send_json({"type": "paired"})
        await hub.send_tv({"type": "remote_status", "paired": len(hub.remotes)})
        while True:
            message = await ws.receive_json()
            if message.get("type") in {"key", "pointer", "text", "command"}:
                await hub.send_tv(message)
    except (WebSocketDisconnect, asyncio.TimeoutError):
        pass
    finally:
        hub.remotes.pop(ws, None)
        await hub.send_tv({"type": "remote_status", "paired": len(hub.remotes)})

import os, sys, platform, socket, threading, time, io, json, secrets
sys.path.insert(0, os.path.dirname(__file__))
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import qrcode
from adapters import linux_hw, windows_hw

hw = windows_hw if platform.system() == "Windows" else linux_hw
app = FastAPI(title="OpenDeck Host")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

CFG_PATH = os.path.expanduser("~/.opendeck_config.json")
cfg = json.load(open(CFG_PATH)) if os.path.exists(CFG_PATH) else {"token": secrets.token_hex(8), "curve": ((35, 30), (55, 50), (70, 80), (85, 100))}
json.dump(cfg, open(CFG_PATH, "w"))
TOKEN = cfg["token"]
STATE = {"auto_fan": True, "curve": cfg["curve"], "last_fan": 40, "phone": {"battery": "N/A", "device": "Not paired", "ping": False}}

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("1.1.1.1", 80)); ip = s.getsockname().pop(0); s.close(); return ip
    except Exception: return "127.0.0.1"

def auth(token: str):
    if token != TOKEN: raise HTTPException(403)

@app.get("/api/autoconfig")
def autoconfig(): return {"token": TOKEN, "name": socket.gethostname()}

@app.get("/api/status")
def status(token: str = ""):
    auth(token)
    res = {"telemetry": hw.get_telemetry(), "state": STATE}
    STATE["phone"]["ping"] = False
    return res

@app.post("/api/fan/manual")
def manual_fan(pct: int, token: str = ""):
    auth(token); STATE["auto_fan"] = False; STATE["last_fan"] = pct
    return {"msg": hw.apply_fan(pct)}

@app.post("/api/action/{cmd}")
def run_action(cmd: str, val: str = "", token: str = ""):
    auth(token)
    if cmd == "stealth": return {"msg": hw.stealth_mode()}
    if cmd == "lock": return {"msg": hw.lock_pc()}
    if cmd == "unlock": return {"msg": hw.unlock_pc()}
    if cmd == "display": return {"msg": hw.set_display(val or "off")}
    if cmd == "power": return {"msg": hw.set_power_profile(val or "eco")}
    if cmd in ("mute", "vol", "media", "tts"): return {"msg": hw.audio_cmd(cmd, val)}
    if cmd in ("move", "click", "type"): return {"msg": hw.input_cmd(cmd, val)}
    if cmd == "timer": return {"msg": hw.timer_cmd(val or "0")}
    if cmd == "preset":
        presets = {"silent": ((35,25),(55,40),(70,65),(85,90)), "balanced": ((35,30),(55,50),(70,80),(85,100)), "turbo": ((30,50),(50,75),(65,95),(75,100))}
        STATE["curve"] = presets.get(val, presets["balanced"]); STATE["auto_fan"] = True
        return {"msg": f"Fan preset: {val}"}
    if cmd == "ping_phone": STATE["phone"]["ping"] = True; return {"msg": "Ringing phone!"}
    return {"msg": f"Done: {cmd}"}

@app.post("/api/phone/sync")
def phone_sync(data: dict = Body(...), token: str = ""):
    auth(token); STATE["phone"].update(data)
    if data.get("clipboard"): hw.set_clip(data["clipboard"])
    return {"msg": "Synced", "pc_clipboard": hw.get_clip()}

@app.get("/qr.png")
def qr_png():
    img = qrcode.make(json.dumps({"ip": get_ip(), "port": 9000, "token": TOKEN, "name": socket.gethostname()}))
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")

@app.get("/", response_class=HTMLResponse)
def home():
    return f"<html><body style='background:#0b0f17;color:#fff;font-family:sans-serif;text-align:center;padding:30px'><h2>⚡ OpenDeck Host</h2><img src='/qr.png' width='200'><p>Phone App URL: <b>http://{get_ip()}:9000/app/</b></p><button style='padding:12px 20px;background:#db2777;color:#fff;border:none;border-radius:10px;font-weight:bold' onclick=\"fetch('/api/action/ping_phone?token={TOKEN}',{{method:'POST'}})\">🔔 Find / Ring My Phone</button></body></html>"

@app.get("/api/screen.jpg")
def screen_jpg(token: str = ""):
    auth(token)
    img = hw.take_screen() if hasattr(hw, "take_screen") else ""
    if img and os.path.exists(img): return FileResponse(img, media_type="image/jpeg")
    raise HTTPException(404)

@app.get("/api/rgb/info")
def rgb_info(token: str = ""):
    auth(token)
    return hw.rgb_status() if hasattr(hw, "rgb_status") else {"installed": False}

@app.post("/api/rgb/{cmd}")
def rgb_ctrl(cmd: str, val: str = "", token: str = ""):
    auth(token)
    if cmd == "install": return {"msg": hw.install_rgb() if hasattr(hw, "install_rgb") else "Not supported"}
    return {"msg": hw.set_rgb(cmd, val or "ff0055") if hasattr(hw, "set_rgb") else "RGB updated"}

app.mount("/app", StaticFiles(directory=os.path.expanduser("~/OpenDeck/mobile-app/build/web"), html=True), name="app")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9000)

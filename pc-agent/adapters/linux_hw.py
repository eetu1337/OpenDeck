import subprocess, shutil, os, psutil

def _env():
    e = os.environ.copy()
    uid = os.getuid()
    e["XDG_RUNTIME_DIR"] = f"/run/user/{uid}"
    e["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path=/run/user/{uid}/bus"
    for w in ("wayland-1", "wayland-0"):
        if os.path.exists(f"/run/user/{uid}/{w}"):
            e["WAYLAND_DISPLAY"] = w
            break
    return e

def get_telemetry():
    m = psutil.virtual_memory()
    k = psutil.disk_usage("/")
    return {"os": "Linux", "cpu": psutil.cpu_percent(), "ram": f"{m.used/1e9:.1f}/{m.total/1e9:.0f}GB", "disk": f"{k.used//1e9}/{k.total//1e9}GB"}

def apply_fan(pct):
    pct = max(20, min(100, int(pct)))
    if shutil.which("liquidctl"):
        subprocess.Popen(f"sudo liquidctl initialize all; sudo liquidctl set fan speed {pct}", shell=True)
    return f"Fan {pct}%"

def set_power_profile(mode):
    if mode == "turbo":
        subprocess.run("echo 1 | sudo tee /sys/devices/system/cpu/cpufreq/boost >/dev/null && sudo nvidia-smi -pl 180 >/dev/null", shell=True)
    else:
        subprocess.run("echo 0 | sudo tee /sys/devices/system/cpu/cpufreq/boost >/dev/null && sudo nvidia-smi -pl 90 >/dev/null", shell=True)
    return f"Power: {mode}"

def set_display(state):
    subprocess.Popen(["kscreen-doctor", "--dpms", state], env=_env())
    return f"Monitor {state.upper()}"

def lock_pc():
    subprocess.run(["sudo", "/usr/bin/loginctl", "lock-sessions"])
    return "PC Locked"

def unlock_pc():
    u = os.getenv("USER", "eetul")
    subprocess.run(["sudo", "/usr/bin/faillock", "--user", u, "--reset"])
    subprocess.run(["sudo", "/usr/bin/loginctl", "unlock-sessions"])
    return "PC Unlocked"

def stealth_mode():
    subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"], env=_env())
    subprocess.run("ydotool key 125:1 32:1 32:0 125:0", shell=True)
    lock_pc()
    return "Stealth Mode Active!"

def audio_cmd(cmd, val=""):
    e = _env()
    if cmd == "mute": subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"], env=e); return "Mute toggled"
    if cmd == "vol": subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{val}%"], env=e); return f"Volume {val}%"
    if cmd == "media": subprocess.run(["playerctl", val], env=e); return f"Media: {val}"
    if cmd == "tts": subprocess.Popen(f"espeak-ng {repr(val)} --stdout | pw-play -", shell=True, env=e); return "Spoke on PC"
    return "Done"

def set_clip(text):
    try: subprocess.run(["wl-copy"], input=text.encode(), env=_env())
    except Exception: pass

def get_clip():
    try: return subprocess.run(["wl-paste"], capture_output=True, text=True, env=_env()).stdout
    except Exception: return ""

def input_cmd(kind, val=""):
    if kind == "move":
        dx, dy = val.split(",")
        subprocess.run(["ydotool", "mousemove", "-x", dx, "-y", dy])
    elif kind == "click":
        subprocess.run(["ydotool", "click", "0xC1" if val == "right" else "0xC0"])
    elif kind == "type":
        subprocess.run(["ydotool", "type", val])
    return "Input sent"

def timer_cmd(mins):
    m = int(mins)
    if m <= 0: subprocess.run(["sudo", "/usr/bin/shutdown", "-c"]); return "Timer cancelled"
    subprocess.run(["sudo", "/usr/bin/shutdown", "-h", f"+{m}"]); return f"Shutdown in {m}m"

def take_screen():
    path = "/tmp/opendeck_scr.jpg"
    e = _env()
    if shutil.which("spectacle"):
        subprocess.run(["spectacle", "-b", "-n", "-o", path], env=e)
    elif shutil.which("grim"):
        subprocess.run(["grim", path], env=e)
    return path if os.path.exists(path) else ""

def rgb_status():
    return {"installed": bool(shutil.which("openrgb") or shutil.which("liquidctl"))}

def install_rgb():
    if shutil.which("pacman"):
        subprocess.Popen("sudo pacman -S --needed --noconfirm openrgb liquidctl", shell=True)
        return "Installing OpenRGB & liquidctl..."
    if shutil.which("apt"):
        subprocess.Popen("sudo apt update && sudo apt install -y openrgb liquidctl", shell=True)
        return "Installing OpenRGB & liquidctl..."
    return "Install OpenRGB from openrgb.org"

def set_rgb(mode, hex_col="ff0055"):
    c = hex_col.lstrip("#")
    if mode == "off":
        if shutil.which("openrgb"): subprocess.Popen("openrgb --mode Direct --color 000000; openrgb -p off", shell=True)
        if shutil.which("liquidctl"): subprocess.Popen("sudo liquidctl initialize all; sudo liquidctl set led color off; sudo liquidctl set led color fixed 000000", shell=True)
        return "RGB Turned Off"
    if mode == "rainbow":
        if shutil.which("openrgb"): subprocess.Popen("openrgb --mode 'Spectrum Cycle'", shell=True)
        if shutil.which("liquidctl"): subprocess.Popen("sudo liquidctl set led color super-fixed ff00ff 00ffff ff0000 00ff00", shell=True)
        return "RGB Rainbow"
    if shutil.which("openrgb"): subprocess.Popen(f"openrgb --mode Direct --color {c}", shell=True)
    if shutil.which("liquidctl"): subprocess.Popen(f"sudo liquidctl set led color fixed {c}", shell=True)
    return f"RGB #{c}"

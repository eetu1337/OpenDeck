import subprocess, ctypes, os, shutil, psutil

def get_telemetry():
    m = psutil.virtual_memory()
    k = psutil.disk_usage("C:/")
    return {"os": "Windows 11", "cpu": psutil.cpu_percent(), "ram": f"{m.used/1e9:.1f}/{m.total/1e9:.0f}GB", "disk": f"{k.used//1e9}/{k.total//1e9}GB"}

def apply_fan(pct):
    return f"Windows fan target: {max(20, min(100, int(pct)))}%"

def set_power_profile(mode):
    guid = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c" if mode == "turbo" else "a1841308-3541-4fab-bc81-f71556f20b4a"
    subprocess.run(["powercfg", "/setactive", guid], capture_output=True)
    return f"Power: {mode}"

def set_display(state):
    ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2 if state == "off" else -1)
    return f"Monitor {state.upper()}"

def lock_pc():
    ctypes.windll.user32.LockWorkStation()
    return "PC Locked"

def unlock_pc():
    return "Windows requires PIN/Hello on lock screen"

def stealth_mode():
    ctypes.windll.user32.keybd_event(0xAD, 0, 0, 0)
    lock_pc()
    return "Stealth Mode Active!"

def audio_cmd(cmd, val=""):
    if cmd == "mute": ctypes.windll.user32.keybd_event(0xAD, 0, 0, 0); return "Mute toggled"
    if cmd == "media":
        vk = 0xB0 if val == "next" else 0xB3
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        return f"Media: {val}"
    if cmd == "tts":
        subprocess.Popen(["powershell", "-Command", f"Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak({repr(val)})"])
        return "Spoke on PC"
    return f"Audio {cmd}"

def set_clip(text):
    subprocess.run(["powershell", "-Command", f"Set-Clipboard -Value {repr(text)}"], capture_output=True)

def get_clip():
    return subprocess.run(["powershell", "-Command", "Get-Clipboard"], capture_output=True, text=True).stdout.strip()

def input_cmd(kind, val=""):
    if kind == "click":
        flag = 0x0008 if val == "right" else 0x0002
        ctypes.windll.user32.mouse_event(flag, 0, 0, 0, 0)
        ctypes.windll.user32.mouse_event(flag << 1, 0, 0, 0, 0)
    return "Input sent"

def timer_cmd(mins):
    m = int(mins)
    if m <= 0: subprocess.run(["shutdown", "/a"], capture_output=True); return "Timer cancelled"
    subprocess.run(["shutdown", "/s", "/t", str(m * 60)], capture_output=True); return f"Shutdown in {m}m"

def take_screen():
    path = os.path.join(os.getenv("TEMP", "C:/Windows/Temp"), "opendeck_scr.jpg")
    ps = f"Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height; $g=[System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size); $bmp.Save('{path}',[System.Drawing.Imaging.ImageFormat]::Jpeg)"
    subprocess.run(["powershell", "-Command", ps], capture_output=True)
    return path if os.path.exists(path) else ""

def rgb_status():
    return {"installed": bool(shutil.which("openrgb"))}

def install_rgb():
    subprocess.Popen(["winget", "install", "-e", "--id", "CalcProgrammer1.OpenRGB"], shell=True)
    return "Installing OpenRGB via winget..."

def set_rgb(mode, hex_col="ff0055"):
    c = hex_col.lstrip("#")
    if shutil.which("openrgb"):
        if mode == "off": subprocess.Popen("openrgb --mode Direct --color 000000", shell=True)
        elif mode == "rainbow": subprocess.Popen("openrgb --mode \"Spectrum Cycle\"", shell=True)
        else: subprocess.Popen(f"openrgb --mode Direct --color {c}", shell=True)
    return f"RGB {mode}"

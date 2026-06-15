# =============================================================================
#  FRIDAY AI Assistant — config.py
#  Central configuration: API keys, settings, app paths, feature flags
# =============================================================================

import os

# ---------------------------------------------------------------------------
#  API KEYS  (fill these in before running FRIDAY)
# ---------------------------------------------------------------------------

# Picovoice (Porcupine wake word) — get free key at console.picovoice.ai
PICOVOICE_ACCESS_KEY = ""

# Anthropic Claude — get key at console.anthropic.com
CLAUDE_API_KEY = ""

# ElevenLabs (optional premium voice) — get free key at elevenlabs.io
ELEVENLABS_API_KEY = ""
ELEVENLABS_VOICE_ID = "EXAVITQu4vr4xnSDxMaL"   # Default: "Bella" voice

# ---------------------------------------------------------------------------
#  FEATURE FLAGS
# ---------------------------------------------------------------------------

# Set True to use ElevenLabs for speech instead of pyttsx3 (needs API key above)
USE_ELEVENLABS = False

# Set True once you have placed hey_friday.ppn in the FRIDAY folder
USE_CUSTOM_WAKE_WORD = False

# Set True once you have placed credentials.json in the FRIDAY folder
USE_GOOGLE_CLOUD_API = False

# ---------------------------------------------------------------------------
#  VOICE SETTINGS
# ---------------------------------------------------------------------------

VOICE_RATE         = 165     # Words per minute for pyttsx3
VOICE_VOLUME       = 1.0     # 0.0 – 1.0
VOICE_INDEX        = 1       # 0 = male, 1 = female (depends on installed voices)

MIC_ENERGY_THRESHOLD        = 300    # Microphone sensitivity
MIC_DYNAMIC_ENERGY          = True   # Auto-adjust to room noise
MIC_AMBIENT_CALIBRATION     = 0.5   # Seconds to calibrate for ambient noise
MIC_TIMEOUT                 = 5     # Seconds of silence before giving up
MIC_PHRASE_TIME_LIMIT       = 8     # Maximum seconds per voice command

# ---------------------------------------------------------------------------
#  WAKE WORD SETTINGS
# ---------------------------------------------------------------------------

# Path to your custom .ppn file (download from console.picovoice.ai/ppn)
CUSTOM_WAKE_WORD_PATH = os.path.join(os.path.dirname(__file__), "hey_friday.ppn")

# Built-in fallback wake word (no file needed)
# Options: "jarvis", "alexa", "hey siri", "ok google", "bumblebee", "porcupine"
FALLBACK_WAKE_WORD = "jarvis"

# ---------------------------------------------------------------------------
#  AI BRAIN SETTINGS
# ---------------------------------------------------------------------------

CLAUDE_MODEL           = "claude-3-5-sonnet-20241022"
MAX_CONVERSATION_TURNS = 10      # Number of past exchanges to remember
MAX_TOKENS             = 256     # Keep replies short and snappy

SYSTEM_PROMPT = """You are FRIDAY, a personal AI assistant running on Windows. 
You are helpful, concise, and slightly witty — like a smart colleague, not a robot.
Always respond in valid JSON with exactly three fields:
  "action"  — one of the allowed actions listed below
  "target"  — the subject of the action (app name, search query, city, file name, etc.) or empty string ""
  "reply"   — what you say out loud (keep it under 2 sentences, natural and friendly)

Allowed actions:
  open_app, close_app, shutdown, restart, lock, sleep,
  volume_up, volume_down, mute, screenshot,
  search_google, open_file, tell_time, tell_date,
  weather, play_music, open_gmail, open_calendar,
  send_email, chat

Use "chat" when the user just wants to talk and no system action is needed.
Never include markdown, code fences, or any text outside the JSON object.

Example:
{"action": "open_app", "target": "chrome", "reply": "Opening Chrome for you."}
"""

# ---------------------------------------------------------------------------
#  APP PATHS  (edit paths that don't match your system)
# ---------------------------------------------------------------------------

# Fill in your Windows username where needed (replace MAHADESH if different)
_USER = os.environ.get("USERNAME", "MAHADESH")

APP_PATHS = {
    # Browsers
    "chrome":       r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "firefox":      r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "edge":         r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",

    # System
    "notepad":      "notepad.exe",
    "calculator":   "calc.exe",
    "explorer":     "explorer.exe",
    "paint":        "mspaint.exe",
    "cmd":          "cmd.exe",
    "powershell":   "powershell.exe",
    "task manager": "taskmgr.exe",
    "settings":     "ms-settings:",

    # Microsoft Office
    "word":         r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
    "excel":        r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
    "powerpoint":   r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
    "outlook":      r"C:\Program Files\Microsoft Office\root\Office16\OUTLOOK.EXE",

    # Apps (uses your Windows username)
    "spotify":      rf"C:\Users\{_USER}\AppData\Roaming\Spotify\Spotify.exe",
    "discord":      rf"C:\Users\{_USER}\AppData\Local\Discord\Update.exe",
    "vscode":       rf"C:\Users\{_USER}\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "vs code":      rf"C:\Users\{_USER}\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "steam":        r"C:\Program Files (x86)\Steam\Steam.exe",
    "vlc":          r"C:\Program Files\VideoLAN\VLC\vlc.exe",
    "zoom":         rf"C:\Users\{_USER}\AppData\Roaming\Zoom\bin\Zoom.exe",
    "telegram":     rf"C:\Users\{_USER}\AppData\Roaming\Telegram Desktop\Telegram.exe",
    "whatsapp":     rf"C:\Users\{_USER}\AppData\Local\WhatsApp\WhatsApp.exe",
}

# ---------------------------------------------------------------------------
#  FILE SEARCH SETTINGS
# ---------------------------------------------------------------------------

# Folders to search first (in order), then falls back to full C: drive
FILE_SEARCH_DIRS = [
    os.path.expanduser("~/Documents"),
    os.path.expanduser("~/Downloads"),
    os.path.expanduser("~/Desktop"),
    os.path.expanduser("~/Music"),
    os.path.expanduser("~/Videos"),
    os.path.expanduser("~/Pictures"),
]

# ---------------------------------------------------------------------------
#  SOUNDS
# ---------------------------------------------------------------------------

SOUNDS_DIR = os.path.join(os.path.dirname(__file__), "sounds")

SOUND_FILES = {
    "wake_beep":    os.path.join(SOUNDS_DIR, "wake_beep.wav"),
    "ready_tone":   os.path.join(SOUNDS_DIR, "ready_tone.wav"),
    "error_sound":  os.path.join(SOUNDS_DIR, "error_sound.wav"),
}

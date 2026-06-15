# FRIDAY AI Assistant

> Your personal voice-controlled AI assistant for Windows — powered by Claude AI, Porcupine wake word detection, and Google services.

---

## Prerequisites (install ONCE before anything else)

### 1. Python 3.11
- Download from [python.org](https://python.org)
- ✅ Tick **"Add Python to PATH"** during install

### 2. Microsoft C++ Build Tools (required for PyAudio)
- Download from [visualstudio.microsoft.com](https://visualstudio.microsoft.com/downloads/#build-tools-for-visual-studio-2022)
- Choose **"Desktop development with C++"**
- Install it, then restart your PC

---

## Setup (step by step)

### Step 1 — Create the virtual environment
Open Command Prompt, navigate to the FRIDAY folder, and run:
```cmd
cd "C:\Users\MAHADESH\OneDrive\Desktop\FRIDAY"
python -m venv env
```

### Step 2 — Activate it
```cmd
env\Scripts\activate
```
You will see `(env)` at the start of your prompt. **Always activate before running FRIDAY.**

### Step 3 — Install dependencies
```cmd
pip install -r requirements.txt
```
> ⚠️ If `pyaudio` fails, make sure C++ Build Tools are installed first.

### Step 4 — Generate sound effects
```cmd
python generate_sounds.py
```
This creates the chime `.wav` files in the `sounds/` folder.

### Step 5 — Add your API keys
Open `config.py` in VS Code and fill in:

| Key | Where to get it | Free? |
|-----|----------------|-------|
| `PICOVOICE_ACCESS_KEY` | [console.picovoice.ai](https://console.picovoice.ai) | ✅ Yes |
| `CLAUDE_API_KEY` | [console.anthropic.com](https://console.anthropic.com) | ✅ Free trial credits |
| `ELEVENLABS_API_KEY` | [elevenlabs.io](https://elevenlabs.io) | ✅ 10k chars/month free |

---

## Running FRIDAY

### Method A — Double-click launcher
Double-click `start_friday.bat`

### Method B — Terminal
```cmd
cd "C:\Users\MAHADESH\OneDrive\Desktop\FRIDAY"
env\Scripts\activate
python main.py
```

---

## How to use FRIDAY

1. FRIDAY starts and says **"All systems online. FRIDAY is ready."**
2. Say **"Jarvis"** (or your custom wake word) → FRIDAY beeps and says *"Yes? I'm listening."*
3. Give your command naturally
4. FRIDAY speaks back and performs the action
5. Say **"Goodbye Friday"** to shut down cleanly

### Example commands

| Say | What happens |
|-----|-------------|
| "Open Chrome" | Chrome opens |
| "What time is it?" | FRIDAY tells you the time |
| "Search Google for Python tutorials" | Opens top result in browser |
| "Play lo-fi music" | Searches YouTube and opens it |
| "Volume up" | System volume increases |
| "Take a screenshot" | Screenshot saved to Desktop |
| "What's the weather in London?" | Opens Google weather |
| "Open my Gmail" | Opens Gmail in browser |
| "Lock my computer" | Locks the screen |
| "Goodbye Friday" | FRIDAY shuts down cleanly |

---

## Custom Wake Word ("Hey Friday")

1. Go to [console.picovoice.ai/ppn](https://console.picovoice.ai/ppn)
2. Record yourself saying "Hey Friday" several times
3. Download the `.ppn` file
4. Place it in the FRIDAY folder as `hey_friday.ppn`
5. In `config.py`, set:
   ```python
   USE_CUSTOM_WAKE_WORD = True
   ```

---

## Auto-start with Windows

### Method — Startup Folder
1. Create a shortcut to `start_friday.bat`
2. Press `Win + R`, type `shell:startup`, press Enter
3. Place the shortcut in the folder that opens

### Method — Task Scheduler
1. Open **Task Scheduler**
2. Click **Create Basic Task**
3. Name: `FRIDAY`
4. Trigger: **When I log on**
5. Action: **Start a program**
6. Program: `C:\Users\MAHADESH\OneDrive\Desktop\FRIDAY\env\Scripts\python.exe`
7. Arguments: `C:\Users\MAHADESH\OneDrive\Desktop\FRIDAY\main.py`
8. Finish

---

## Google Cloud API Setup (optional — for reading Gmail & Calendar)

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project named **FRIDAY**
3. Enable: Gmail API, Google Calendar API, Google Drive API
4. Go to **Credentials → Create Credentials → OAuth 2.0 Client ID → Desktop App**
5. Download the JSON file, rename it `credentials.json`
6. Place `credentials.json` in the FRIDAY folder
7. In `config.py`, set:
   ```python
   USE_GOOGLE_CLOUD_API = True
   ```
8. First run: a browser window opens for Google login → `token.json` is saved automatically

---

## Module Self-Tests

Each module can be tested independently:
```cmd
python voice.py          # Test microphone + TTS
python controller.py     # Test app control, time, screenshot
python brain.py          # Test Claude AI (needs CLAUDE_API_KEY)
python wake_word.py      # Test Porcupine (needs PICOVOICE_ACCESS_KEY)
python google_services.py  # Test Google search + YouTube
```

---

## Folder Structure

```
FRIDAY/
├── main.py              ← Entry point, main loop
├── voice.py             ← Mic input + TTS output
├── wake_word.py         ← Porcupine wake word listener
├── brain.py             ← Claude AI integration
├── controller.py        ← PC control (apps, volume, files)
├── google_services.py   ← Google Search, Gmail, Calendar
├── config.py            ← API keys + all settings
├── generate_sounds.py   ← Run once to create sound files
├── requirements.txt     ← pip dependencies
├── start_friday.bat     ← One-click launcher
├── sounds/
│   ├── wake_beep.wav
│   ├── ready_tone.wav
│   └── error_sound.wav
├── env/                 ← Virtual environment (auto-created)
├── hey_friday.ppn       ← Custom wake word (optional)
├── credentials.json     ← Google OAuth (optional)
└── token.json           ← Google auth token (auto-created)
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `pyaudio` install fails | Install Microsoft C++ Build Tools first |
| FRIDAY can't hear me | Increase `MIC_ENERGY_THRESHOLD` in `config.py` |
| Wake word not triggering | Check `PICOVOICE_ACCESS_KEY` is correct |
| Claude not responding | Check `CLAUDE_API_KEY` and internet connection |
| App not opening | Check/update the path in `APP_PATHS` in `config.py` |
| `(env)` not showing | Run `env\Scripts\activate` first |

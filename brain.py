# =============================================================================
#  FRIDAY AI Assistant — brain.py
#  AI reasoning layer — sends commands to Claude and returns structured actions
#  Falls back to local keyword parser when no Claude API key is set.
# =============================================================================

import os
import json
import logging
from typing import Optional

import config

# ---------------------------------------------------------------------------
#  Local keyword-based command parser (works with zero API keys)
# ---------------------------------------------------------------------------

_LOCAL_RULES = [
    # App opening
    (["open chrome", "launch chrome", "start chrome"],           "open_app",     "chrome"),
    (["open firefox", "launch firefox"],                          "open_app",     "firefox"),
    (["open edge", "launch edge"],                                "open_app",     "edge"),
    (["open notepad", "launch notepad"],                          "open_app",     "notepad"),
    (["open calculator", "open calc", "launch calculator"],       "open_app",     "calculator"),
    (["open spotify", "launch spotify", "play spotify"],          "open_app",     "spotify"),
    (["open discord", "launch discord"],                          "open_app",     "discord"),
    (["open vs code", "open vscode", "launch vs code"],           "open_app",     "vscode"),
    (["open word", "launch word", "open microsoft word"],         "open_app",     "word"),
    (["open excel", "launch excel", "open microsoft excel"],      "open_app",     "excel"),
    (["open powerpoint", "launch powerpoint"],                    "open_app",     "powerpoint"),
    (["open file explorer", "open explorer", "open files"],       "open_app",     "explorer"),
    (["open paint", "launch paint"],                              "open_app",     "paint"),
    (["open task manager"],                                       "open_app",     "task manager"),
    (["open settings", "open windows settings"],                  "open_app",     "settings"),
    (["open steam", "launch steam"],                              "open_app",     "steam"),
    (["open vlc", "launch vlc"],                                  "open_app",     "vlc"),
    (["open zoom", "launch zoom"],                                "open_app",     "zoom"),
    (["open telegram", "launch telegram"],                        "open_app",     "telegram"),
    (["open whatsapp", "launch whatsapp"],                        "open_app",     "whatsapp"),

    # App closing
    (["close chrome", "shut chrome"],                             "close_app",    "chrome"),
    (["close firefox"],                                           "close_app",    "firefox"),
    (["close notepad"],                                           "close_app",    "notepad"),
    (["close spotify"],                                           "close_app",    "spotify"),
    (["close discord"],                                           "close_app",    "discord"),
    (["close vs code", "close vscode"],                           "close_app",    "vscode"),

    # System power
    (["shut down", "shutdown", "shut down the computer",
      "turn off", "power off"],                                   "shutdown",     ""),
    (["restart", "reboot", "restart the computer"],               "restart",      ""),
    (["lock", "lock screen", "lock the screen",
      "lock my computer", "lock my pc"],                          "lock",         ""),
    (["sleep", "go to sleep", "put to sleep"],                    "sleep",        ""),

    # Volume
    (["volume up", "increase volume", "louder",
      "turn it up", "raise volume"],                              "volume_up",    ""),
    (["volume down", "decrease volume", "quieter",
      "turn it down", "lower volume"],                            "volume_down",  ""),
    (["mute", "mute audio", "silence",
      "unmute", "toggle mute"],                                   "mute",         ""),

    # Screenshot
    (["screenshot", "take a screenshot", "capture screen",
      "take screenshot"],                                          "screenshot",   ""),

    # Time & Date
    (["what time", "current time", "tell me the time",
      "what's the time", "whats the time"],                       "tell_time",    ""),
    (["what date", "today's date", "what day is it",
      "what is today", "todays date"],                            "tell_date",    ""),

    # Google & Web
    (["open youtube", "launch youtube", "go to youtube"],         "play_music",   ""),
    (["open gmail", "check email", "check gmail",
      "open my email"],                                           "open_gmail",   ""),
    (["open calendar", "open google calendar",
      "check calendar"],                                          "open_calendar",""),

    # Goodbye
    (["goodbye friday", "bye friday", "goodbye",
      "shut down friday", "exit", "stop friday"],                 "goodbye",      ""),
]


def _local_parse(command: str) -> dict:
    """
    Rule-based command parser — no API key needed.
    Matches common voice commands to actions using keyword lookup.
    """
    cmd = command.lower().strip()

    # Direct keyword match
    for phrases, action, target in _LOCAL_RULES:
        for phrase in phrases:
            if phrase in cmd:
                return _build_local_response(action, target, cmd)

    # Dynamic extractions — things we can't hardcode entirely

    # "open [app]" — generic
    if cmd.startswith("open ") or cmd.startswith("launch ") or cmd.startswith("start "):
        app = cmd.replace("open ", "").replace("launch ", "").replace("start ", "").strip()
        return {"action": "open_app", "target": app,
                "reply": f"Opening {app}."}

    # "close [app]" — generic
    if cmd.startswith("close ") or cmd.startswith("shut "):
        app = cmd.replace("close ", "").replace("shut ", "").strip()
        return {"action": "close_app", "target": app,
                "reply": f"Closing {app}."}

    # "search for [query]" / "google [query]"
    if "search" in cmd or "google" in cmd:
        query = (cmd.replace("search google for", "")
                    .replace("search for", "")
                    .replace("google", "")
                    .replace("search", "")
                    .strip())
        return {"action": "search_google", "target": query,
                "reply": f"Searching Google for {query}."}

    # "play [song/artist]" on YouTube
    if "play" in cmd:
        query = cmd.replace("play", "").strip()
        return {"action": "play_music", "target": query,
                "reply": f"Playing {query} on YouTube."}

    # "weather in [city]" / "weather [city]"
    if "weather" in cmd:
        city = cmd.replace("weather in", "").replace("weather", "").strip() or "current location"
        return {"action": "weather", "target": city,
                "reply": f"Checking the weather in {city}."}

    # "find file [name]" / "open file [name]"
    if "find file" in cmd or "open file" in cmd:
        name = cmd.replace("find file", "").replace("open file", "").strip()
        return {"action": "open_file", "target": name,
                "reply": f"Searching for {name}."}

    # Fallback — unknown command
    return {
        "action": "chat",
        "target": "",
        "reply": ("I heard you but I need my Claude API key to understand that. "
                  "Add CLAUDE_API_KEY to config.py for full AI support. "
                  "I can still open apps, control volume, and search the web!")
    }


def _build_local_response(action: str, target: str, cmd: str) -> dict:
    """Build a friendly spoken reply for a locally-parsed action."""
    replies = {
        "open_app":     f"Opening {target}.",
        "close_app":    f"Closing {target}.",
        "shutdown":     "Shutting down your computer in 5 seconds.",
        "restart":      "Restarting in 5 seconds.",
        "lock":         "Locking your screen.",
        "sleep":        "Going to sleep.",
        "volume_up":    "Volume increased.",
        "volume_down":  "Volume decreased.",
        "mute":         "Toggling mute.",
        "screenshot":   "Taking a screenshot.",
        "tell_time":    "",   # handled by controller
        "tell_date":    "",   # handled by controller
        "play_music":   "Opening YouTube.",
        "open_gmail":   "Opening Gmail.",
        "open_calendar":"Opening Google Calendar.",
        "goodbye":      "Goodbye! Have a great day.",
        "search_google":f"Searching Google.",
        "weather":      f"Checking the weather.",
    }
    return {
        "action":  action,
        "target":  target,
        "reply":   replies.get(action, f"Sure, doing that now."),
    }

logging.basicConfig(level=logging.INFO, format="[BRAIN] %(message)s")
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
#  Conversation memory
# ---------------------------------------------------------------------------

_conversation_history: list[dict] = []   # Rolling list of {role, content} dicts

# ---------------------------------------------------------------------------
#  Main interface
# ---------------------------------------------------------------------------

def ask_friday(command: str) -> dict:
    """
    Send a voice command to Claude AI and return a structured response dict.
    Falls back to local keyword parser when no Claude API key is set.

    Returns:
        {
            "action": str,    # one of the allowed action strings
            "target": str,    # subject of the action (may be empty)
            "reply":  str,    # spoken response text
        }
    On any failure, returns a safe fallback dict.
    """
    global _conversation_history

    # ── No API key: use local rule-based parser ──────────────────────────────
    if not config.CLAUDE_API_KEY:
        log.info("No Claude key — using local parser.")
        return _local_parse(command)

    # Append the new user command to history
    _conversation_history.append({"role": "user", "content": command})

    # Trim history to the rolling window
    if len(_conversation_history) > config.MAX_CONVERSATION_TURNS * 2:
        _conversation_history = _conversation_history[-(config.MAX_CONVERSATION_TURNS * 2):]

    # ── Claude API mode ──────────────────────────────────────────────────────
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=config.CLAUDE_API_KEY)

        message = client.messages.create(
            model      = config.CLAUDE_MODEL,
            max_tokens = config.MAX_TOKENS,
            system     = config.SYSTEM_PROMPT,
            messages   = _conversation_history,
        )

        raw_text = message.content[0].text.strip()
        log.info(f"Claude raw response: {raw_text!r}")

        response = _parse_response(raw_text)

        # Append Claude's reply to history for context continuity
        _conversation_history.append({"role": "assistant", "content": raw_text})

        return response

    except Exception as exc:
        err = str(exc).lower()
        if "authentication" in err or "invalid api key" in err or "401" in err:
            log.error("Claude API authentication failed — check your API key.")
            return _error_response("My API key seems invalid. Please check config.py.")
        elif "rate limit" in err or "429" in err:
            log.error("Claude API rate limit hit.")
            return _error_response("I'm being asked too many questions at once — try again in a moment.")
        elif "connection" in err or "network" in err:
            log.error("Cannot connect to Claude API.")
            return _error_response("I can't reach my servers — please check your internet connection.")
        else:
            log.error(f"Unexpected brain error: {exc}")
            return _error_response("Something went wrong on my end. Let's try that again.")


# ---------------------------------------------------------------------------
#  Response parsing
# ---------------------------------------------------------------------------

def _parse_response(raw_text: str) -> dict:
    """
    Parse Claude's JSON response, with multiple fallback strategies.
    Claude is instructed to return pure JSON but may occasionally wrap it.
    """
    # Strategy 1: direct parse
    try:
        data = json.loads(raw_text)
        return _validate(data)
    except json.JSONDecodeError:
        pass

    # Strategy 2: extract first {...} block from the string
    try:
        start = raw_text.index("{")
        end   = raw_text.rindex("}") + 1
        data  = json.loads(raw_text[start:end])
        return _validate(data)
    except (ValueError, json.JSONDecodeError):
        pass

    # Strategy 3: treat the whole thing as a conversational reply
    log.warning("Could not parse JSON from Claude response — treating as chat.")
    return {
        "action": "chat",
        "target": "",
        "reply":  raw_text[:300],   # cap to 300 chars for safety
    }


def _validate(data: dict) -> dict:
    """Ensure the response dict has all required fields with correct types."""
    allowed_actions = {
        "open_app", "close_app", "shutdown", "restart", "lock", "sleep",
        "volume_up", "volume_down", "mute", "screenshot",
        "search_google", "open_file", "tell_time", "tell_date",
        "weather", "play_music", "open_gmail", "open_calendar",
        "send_email", "chat",
    }

    action = str(data.get("action", "chat")).lower().strip()
    if action not in allowed_actions:
        log.warning(f"Unknown action '{action}' — defaulting to 'chat'.")
        action = "chat"

    return {
        "action": action,
        "target": str(data.get("target", "")).strip(),
        "reply":  str(data.get("reply", "")).strip(),
    }


def _error_response(message: str) -> dict:
    """Return a safe error response."""
    return {"action": "chat", "target": "", "reply": message}


# ---------------------------------------------------------------------------
#  Conversation management
# ---------------------------------------------------------------------------

def clear_memory():
    """Wipe conversation history (called on clean restart)."""
    global _conversation_history
    _conversation_history = []
    log.info("Conversation memory cleared.")


def get_memory() -> list[dict]:
    """Return a copy of the current conversation history."""
    return list(_conversation_history)


# ---------------------------------------------------------------------------
#  Quick self-test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== FRIDAY Brain Self-Test ===")

    if not config.CLAUDE_API_KEY:
        print("\n[!] CLAUDE_API_KEY is not set in config.py")
        print("    Set your key and re-run this test.\n")
        print("    Simulating a fallback response instead:\n")
        result = _error_response("API key missing — this is a test fallback.")
        print(result)
    else:
        test_commands = [
            "open chrome",
            "what time is it",
            "search google for the latest news",
        ]
        for cmd in test_commands:
            print(f"\n[YOU] {cmd}")
            result = ask_friday(cmd)
            print(f"[FRIDAY] action={result['action']}  target={result['target']!r}")
            print(f"         reply={result['reply']!r}")

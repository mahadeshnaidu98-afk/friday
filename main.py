# =============================================================================
#  FRIDAY AI Assistant — main.py
#  Master orchestrator — wires all modules into the main event loop
# =============================================================================

import sys
import io
import time
import signal
import logging

# Force UTF-8 output so box-drawing characters render correctly on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
#  Logging setup (before any imports that might log)
# ---------------------------------------------------------------------------

logging.basicConfig(
    level  = logging.INFO,
    format = "[%(name)s] %(levelname)s — %(message)s",
)
log = logging.getLogger("MAIN")

# ---------------------------------------------------------------------------
#  FRIDAY module imports
# ---------------------------------------------------------------------------

import config
import voice
import brain
import controller
import google_services


# =============================================================================
#  STARTUP
# =============================================================================

def startup():
    """Initialise all FRIDAY subsystems and announce readiness."""

    print("""
╔══════════════════════════════════════════╗
║   F R I D A Y   A I   A S S I S T A N T ║
║          Initialising systems…           ║
╚══════════════════════════════════════════╝
""")

    # 1. Voice system
    log.info("Initialising voice system…")
    voice.init_voice()

    # 2. Google Cloud API (optional — only if credentials.json exists)
    if config.USE_GOOGLE_CLOUD_API:
        log.info("Connecting to Google Cloud API…")
        google_services.init_google_api()

    # 3. Validate critical API keys
    _validate_api_keys()

    # 4. Play startup sound and announce
    voice.play_sound("ready_tone")
    time.sleep(0.4)
    voice.speak("All systems online. FRIDAY is ready.")

    print("\n[FRIDAY] Listening for wake word. Say the trigger word to begin.\n")


def _validate_api_keys():
    """Warn loudly at startup if essential API keys are missing."""
    issues = []

    if not config.PICOVOICE_ACCESS_KEY:
        issues.append("PICOVOICE_ACCESS_KEY is missing — wake word detection disabled.")
    if not config.CLAUDE_API_KEY:
        issues.append("CLAUDE_API_KEY is missing — AI brain will not work.")
    if config.USE_ELEVENLABS and not config.ELEVENLABS_API_KEY:
        issues.append("USE_ELEVENLABS is True but ELEVENLABS_API_KEY is missing.")

    if issues:
        print("\n⚠️  Configuration warnings:")
        for issue in issues:
            print(f"   • {issue}")
        print("   Edit config.py to add your API keys.\n")


# =============================================================================
#  MAIN LOOP
# =============================================================================

def main_loop():
    """The heart of FRIDAY — listen, think, act, repeat."""

    import wake_word   # imported here so missing pvporcupine doesn't crash startup

    while True:
        try:
            # ── STEP 1: Wait for wake word ──────────────────────────────────
            wake_word.wait_for_wake_word()

            # ── STEP 2: Acknowledge ─────────────────────────────────────────
            voice.play_sound("wake_beep")
            voice.speak("Yes? I'm listening.")

            # ── STEP 3: Listen for command ──────────────────────────────────
            command = voice.listen()

            if not command:
                voice.speak("I didn't catch that. Try again after the wake word.")
                continue

            print(f"\n[YOU] {command}")

            # ── STEP 4: Check for goodbye / exit commands ───────────────────
            if _is_goodbye(command):
                graceful_shutdown()
                return

            # ── STEP 5: Send to AI brain ────────────────────────────────────
            try:
                response = brain.ask_friday(command)
            except Exception as exc:
                log.error(f"Brain error: {exc}")
                voice.speak("I can't reach my servers right now. Please check your connection.")
                continue

            action = response.get("action", "chat")
            target = response.get("target", "")
            reply  = response.get("reply", "")

            print(f"[FRIDAY] action={action}  target={target!r}")

            # ── STEP 6: Speak the reply ─────────────────────────────────────
            if reply:
                voice.speak(reply)

            # ── STEP 7: Execute the action ──────────────────────────────────
            _dispatch_action(action, target)

        except KeyboardInterrupt:
            graceful_shutdown()
            return

        except Exception as exc:
            log.error(f"Unexpected error in main loop: {exc}", exc_info=True)
            voice.play_sound("error_sound")
            try:
                voice.speak("Something went wrong. I'm still here though — try again.")
            except Exception:
                pass
            # Never crash — continue the loop
            time.sleep(1)


# =============================================================================
#  ACTION DISPATCHER
# =============================================================================

def _dispatch_action(action: str, target: str):
    """Route an action string to the correct handler function."""

    handlers = {
        # App management
        "open_app":       lambda: controller.open_app(target),
        "close_app":      lambda: controller.close_app(target),

        # System power
        "shutdown":       lambda: controller.shutdown_pc(),
        "restart":        lambda: controller.restart_pc(),
        "lock":           lambda: controller.lock_pc(),
        "sleep":          lambda: controller.sleep_pc(),

        # Media
        "volume_up":      lambda: controller.volume_up(),
        "volume_down":    lambda: controller.volume_down(),
        "mute":           lambda: controller.mute_volume(),
        "screenshot":     lambda: controller.take_screenshot(),

        # Information
        "tell_time":      lambda: controller.tell_time(),
        "tell_date":      lambda: controller.tell_date(),

        # File system
        "open_file":      lambda: controller.find_and_open_file(target),

        # Google services
        "search_google":  lambda: google_services.google_search(target),
        "weather":        lambda: google_services.get_weather(target),
        "play_music":     lambda: google_services.open_youtube(target),
        "open_gmail":     lambda: google_services.open_gmail(),
        "open_calendar":  lambda: google_services.open_calendar(),
        "send_email":     lambda: google_services.compose_email(to=target),

        # Chat — reply already spoken, nothing else to do
        "chat":           lambda: None,
    }

    handler = handlers.get(action)
    if handler is None:
        log.warning(f"No handler for action: {action!r}")
        return

    try:
        result = handler()
        # If the handler returns a spoken string, say it
        # (used for tell_time, tell_date, screenshot path, etc.)
        if isinstance(result, str) and result:
            # Only speak if we haven't already spoken the same content
            pass  # reply was already spoken from brain.ask_friday() above
    except Exception as exc:
        log.error(f"Action '{action}' raised an error: {exc}", exc_info=True)
        voice.speak("I ran into a problem with that. Let's try something else.")


# =============================================================================
#  GOODBYE
# =============================================================================

GOODBYE_PHRASES = {
    "goodbye friday", "goodbye", "bye friday", "bye",
    "shut down friday", "shutdown friday", "exit friday",
    "stop friday", "quit friday", "see you later",
    "that's all", "that is all",
}


def _is_goodbye(command: str) -> bool:
    """Return True if the user's command is a farewell."""
    cmd_lower = command.lower().strip()
    return any(phrase in cmd_lower for phrase in GOODBYE_PHRASES)


def graceful_shutdown():
    """Close all resources cleanly and exit."""
    print("\n[FRIDAY] Initiating graceful shutdown…")
    voice.speak("Goodbye. Have a great day!")
    time.sleep(1.5)

    # Clear conversation memory
    brain.clear_memory()

    print("[FRIDAY] All systems offline. Goodbye.\n")
    sys.exit(0)


# =============================================================================
#  SIGNAL HANDLING  (Ctrl+C in terminal)
# =============================================================================

def _handle_signal(signum, frame):
    graceful_shutdown()


signal.signal(signal.SIGINT,  _handle_signal)
signal.signal(signal.SIGTERM, _handle_signal)


# =============================================================================
#  ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    startup()
    main_loop()

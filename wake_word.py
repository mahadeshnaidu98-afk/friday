# =============================================================================
#  FRIDAY AI Assistant — wake_word.py
#  Always-on background wake-word listener using Porcupine (Picovoice)
# =============================================================================

import os
import struct
import logging

import pvporcupine
import pyaudio

import config

logging.basicConfig(level=logging.INFO, format="[WAKE] %(message)s")
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
#  Wake word detection
# ---------------------------------------------------------------------------

def wait_for_wake_word():
    """
    Block until the wake word is detected.
    Uses near-zero CPU — safe to run indefinitely.
    Plays a beep and returns when triggered.
    """

    if not config.PICOVOICE_ACCESS_KEY:
        log.warning("No Picovoice API key set in config.py — skipping wake word detection.")
        log.warning("FRIDAY will listen continuously instead (press Ctrl+C to stop).")
        _wait_without_porcupine()
        return

    porcupine = _build_porcupine()
    if porcupine is None:
        _wait_without_porcupine()
        return

    pa     = pyaudio.PyAudio()
    stream = pa.open(
        rate              = porcupine.sample_rate,
        channels          = 1,
        format            = pyaudio.paInt16,
        input             = True,
        frames_per_buffer = porcupine.frame_length,
    )

    log.info(f"Listening for wake word…")

    try:
        while True:
            pcm = stream.read(porcupine.frame_length, exception_on_overflow=False)
            pcm = struct.unpack_from("h" * porcupine.frame_length, pcm)
            result = porcupine.process(pcm)
            if result >= 0:
                log.info("Wake word detected!")
                break
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()
        porcupine.delete()


def _build_porcupine():
    """
    Build a Porcupine instance.
    Prefers the custom .ppn file; falls back to a built-in keyword.
    Returns None if Porcupine cannot be initialised.
    """
    try:
        if config.USE_CUSTOM_WAKE_WORD and os.path.isfile(config.CUSTOM_WAKE_WORD_PATH):
            log.info(f"Using custom wake word: {config.CUSTOM_WAKE_WORD_PATH}")
            return pvporcupine.create(
                access_key        = config.PICOVOICE_ACCESS_KEY,
                keyword_paths     = [config.CUSTOM_WAKE_WORD_PATH],
            )
        else:
            keyword = config.FALLBACK_WAKE_WORD
            log.info(f"Using built-in wake word: '{keyword}'")
            return pvporcupine.create(
                access_key = config.PICOVOICE_ACCESS_KEY,
                keywords   = [keyword],
            )
    except pvporcupine.PorcupineInvalidArgumentError as exc:
        log.error(f"Porcupine argument error: {exc}")
    except pvporcupine.PorcupineActivationError as exc:
        log.error(f"Porcupine activation error (check your API key): {exc}")
    except pvporcupine.PorcupineActivationLimitError:
        log.error("Porcupine free-tier usage limit reached.")
    except Exception as exc:
        log.error(f"Porcupine initialisation error: {exc}")
    return None


def _wait_without_porcupine():
    """
    Fallback when Porcupine is unavailable.
    Simply waits for the user to press Enter in the terminal so the
    rest of the pipeline can still be tested.
    """
    print("\n[WAKE] Porcupine not available. Press ENTER to simulate a wake-word trigger.\n")
    try:
        input()
    except (KeyboardInterrupt, EOFError):
        raise


# ---------------------------------------------------------------------------
#  Quick self-test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== FRIDAY Wake Word Self-Test ===")
    print("Make sure PICOVOICE_ACCESS_KEY is set in config.py.")
    print("Say your wake word (or press Enter if key is missing)…\n")

    wait_for_wake_word()

    print("\nWake word detected! System would now activate listening mode.")

# =============================================================================
#  FRIDAY AI Assistant — voice.py
#  Microphone input (speech-to-text) and speaker output (text-to-speech)
# =============================================================================

import os
import sys
import time
import threading
import winsound
import logging

import speech_recognition as sr
import pyttsx3

import config

logging.basicConfig(level=logging.INFO, format="[VOICE] %(message)s")
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
#  Internal state
# ---------------------------------------------------------------------------

_speaking    = False   # Lock: True while FRIDAY is speaking (prevents self-hearing)
_recognizer  = None
_microphone  = None
_tts_engine  = None
_elevenlabs_client = None

# ---------------------------------------------------------------------------
#  Initialisation
# ---------------------------------------------------------------------------

def init_voice():
    """Initialise the speech recogniser, microphone, and TTS engine."""
    global _recognizer, _microphone, _tts_engine, _elevenlabs_client

    # --- Speech recogniser ---
    _recognizer = sr.Recognizer()
    _recognizer.energy_threshold        = config.MIC_ENERGY_THRESHOLD
    _recognizer.dynamic_energy_threshold = config.MIC_DYNAMIC_ENERGY

    # --- Microphone ---
    try:
        _microphone = sr.Microphone()
        log.info("Microphone initialised.")
    except OSError as exc:
        log.error(f"No microphone found: {exc}")
        _microphone = None

    # --- TTS engine (pyttsx3 — always available as fallback) ---
    try:
        _tts_engine = pyttsx3.init()
        voices = _tts_engine.getProperty("voices")
        if voices and config.VOICE_INDEX < len(voices):
            _tts_engine.setProperty("voice", voices[config.VOICE_INDEX].id)
        _tts_engine.setProperty("rate",   config.VOICE_RATE)
        _tts_engine.setProperty("volume", config.VOICE_VOLUME)
        log.info("pyttsx3 TTS engine ready.")
    except Exception as exc:
        log.warning(f"pyttsx3 failed to initialise: {exc}")
        _tts_engine = None

    # --- ElevenLabs (optional premium voice) ---
    if config.USE_ELEVENLABS and config.ELEVENLABS_API_KEY:
        try:
            from elevenlabs.client import ElevenLabs
            _elevenlabs_client = ElevenLabs(api_key=config.ELEVENLABS_API_KEY)
            log.info("ElevenLabs client ready.")
        except ImportError:
            log.warning("elevenlabs package not installed. Falling back to pyttsx3.")
        except Exception as exc:
            log.warning(f"ElevenLabs init failed: {exc}. Falling back to pyttsx3.")


# ---------------------------------------------------------------------------
#  Speaking
# ---------------------------------------------------------------------------

def speak(text: str):
    """Convert text to speech. Uses ElevenLabs if enabled, otherwise pyttsx3."""
    global _speaking

    if not text:
        return

    print(f"[FRIDAY] {text}")
    _speaking = True

    try:
        if config.USE_ELEVENLABS and _elevenlabs_client:
            _speak_elevenlabs(text)
        else:
            _speak_pyttsx3(text)
    except Exception as exc:
        log.error(f"TTS error: {exc}")
        # Last-resort fallback: Windows beep so user knows FRIDAY tried
        try:
            winsound.Beep(800, 200)
        except Exception:
            pass
    finally:
        _speaking = False


def _speak_pyttsx3(text: str):
    """Speak using the offline pyttsx3 engine."""
    if _tts_engine is None:
        print(f"[FRIDAY — no TTS] {text}")
        return
    _tts_engine.say(text)
    _tts_engine.runAndWait()


def _speak_elevenlabs(text: str):
    """Speak using ElevenLabs streaming audio."""
    import io
    import pyaudio

    audio_stream = _elevenlabs_client.text_to_speech.convert(
        voice_id   = config.ELEVENLABS_VOICE_ID,
        text       = text,
        model_id   = "eleven_multilingual_v2",
    )

    pa  = pyaudio.PyAudio()
    stream = pa.open(format=pyaudio.paInt16, channels=1, rate=22050, output=True)
    try:
        for chunk in audio_stream:
            if chunk:
                stream.write(chunk)
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()


# ---------------------------------------------------------------------------
#  Listening
# ---------------------------------------------------------------------------

def listen() -> str | None:
    """
    Listen via the microphone and return the recognised text, or None on failure.
    Skips listening while FRIDAY is speaking (_speaking lock).
    """
    global _speaking

    if _microphone is None:
        log.error("No microphone available.")
        return None

    # Wait until FRIDAY has finished speaking
    while _speaking:
        time.sleep(0.05)

    with _microphone as source:
        try:
            log.info("Calibrating for ambient noise…")
            _recognizer.adjust_for_ambient_noise(source,
                                                  duration=config.MIC_AMBIENT_CALIBRATION)
            log.info("Listening…")
            audio = _recognizer.listen(
                source,
                timeout          = config.MIC_TIMEOUT,
                phrase_time_limit = config.MIC_PHRASE_TIME_LIMIT,
            )
        except sr.WaitTimeoutError:
            log.info("No speech detected within timeout.")
            return None
        except Exception as exc:
            log.error(f"Microphone error: {exc}")
            return None

    try:
        text = _recognizer.recognize_google(audio)
        log.info(f"Heard: {text!r}")
        return text.lower().strip()
    except sr.UnknownValueError:
        log.info("Could not understand audio.")
        return None
    except sr.RequestError as exc:
        log.error(f"Google STT API error: {exc}")
        return None


# ---------------------------------------------------------------------------
#  Sound effects
# ---------------------------------------------------------------------------

def play_sound(name: str):
    """
    Play a named sound effect from the sounds/ folder.
    Falls back to a simple Windows beep if the file is missing.
    """
    path = config.SOUND_FILES.get(name)
    if path and os.path.isfile(path):
        try:
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return
        except Exception as exc:
            log.warning(f"Could not play {name}: {exc}")

    # Fallback beeps
    beeps = {
        "wake_beep":   (880, 150),
        "ready_tone":  (660, 300),
        "error_sound": (300, 400),
    }
    freq, dur = beeps.get(name, (500, 200))
    try:
        winsound.Beep(freq, dur)
    except Exception:
        pass


# ---------------------------------------------------------------------------
#  Quick self-test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== FRIDAY Voice Self-Test ===")
    init_voice()

    print("\n[TEST 1] Speaking…")
    speak("Hello! I am FRIDAY, your personal AI assistant. Voice system is online.")

    print("\n[TEST 2] Listening (say something)…")
    result = listen()
    if result:
        speak(f"I heard you say: {result}")
    else:
        print("Nothing heard — microphone may not be set up yet.")

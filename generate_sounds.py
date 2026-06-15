# =============================================================================
#  FRIDAY AI Assistant — generate_sounds.py
#  Generates placeholder .wav chime files using pure Python (no extra libs)
#  Run once: python generate_sounds.py
# =============================================================================

import os
import struct
import math
import wave

SOUNDS_DIR = os.path.join(os.path.dirname(__file__), "sounds")
os.makedirs(SOUNDS_DIR, exist_ok=True)

SAMPLE_RATE = 44100


def _write_wav(filename: str, frames: bytes, n_channels: int = 1):
    path = os.path.join(SOUNDS_DIR, filename)
    with wave.open(path, "w") as wf:
        wf.setnchannels(n_channels)
        wf.setsampwidth(2)          # 16-bit
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(frames)
    print(f"  Created: {path}")


def _tone(frequency: float, duration: float, amplitude: float = 0.6, fade_ms: int = 20) -> bytes:
    """Generate a sine wave tone with fade in/out."""
    n_samples  = int(SAMPLE_RATE * duration)
    fade_n     = int(SAMPLE_RATE * fade_ms / 1000)
    raw        = []

    for i in range(n_samples):
        sample = amplitude * math.sin(2 * math.pi * frequency * i / SAMPLE_RATE)

        # Fade in
        if i < fade_n:
            sample *= i / fade_n
        # Fade out
        elif i > n_samples - fade_n:
            sample *= (n_samples - i) / fade_n

        raw.append(int(sample * 32767))

    return struct.pack(f"<{len(raw)}h", *raw)


def _silence(duration: float) -> bytes:
    n_samples = int(SAMPLE_RATE * duration)
    return struct.pack(f"<{n_samples}h", *([0] * n_samples))


# ── wake_beep.wav — quick double beep ──────────────────────────────────────
def make_wake_beep():
    frames  = _tone(880, 0.10)   # 880 Hz, 100 ms
    frames += _silence(0.05)
    frames += _tone(1046, 0.10)  # 1046 Hz (C6), 100 ms
    _write_wav("wake_beep.wav", frames)


# ── ready_tone.wav — ascending 3-note chime ────────────────────────────────
def make_ready_tone():
    frames  = _tone(523, 0.12)   # C5
    frames += _silence(0.04)
    frames += _tone(659, 0.12)   # E5
    frames += _silence(0.04)
    frames += _tone(784, 0.20)   # G5
    _write_wav("ready_tone.wav", frames)


# ── error_sound.wav — descending two-tone ──────────────────────────────────
def make_error_sound():
    frames  = _tone(440, 0.15)   # A4
    frames += _silence(0.04)
    frames += _tone(300, 0.25)   # D#4
    _write_wav("error_sound.wav", frames)


if __name__ == "__main__":
    print("Generating FRIDAY sound effects…")
    make_wake_beep()
    make_ready_tone()
    make_error_sound()
    print("\nDone! Sound files saved to the sounds/ folder.")

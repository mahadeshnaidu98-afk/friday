# =============================================================================
#  FRIDAY AI Assistant — controller.py
#  PC control: open/close apps, system commands, volume, files, screenshots
# =============================================================================

import os
import sys
import ctypes
import logging
import subprocess
import pathlib
import datetime

import psutil
import pyautogui

import config

logging.basicConfig(level=logging.INFO, format="[CTRL] %(message)s")
log = logging.getLogger(__name__)

# Disable pyautogui failsafe during normal use
# (Moving mouse to top-left will no longer crash the script)
# Set to True if you want the safety net back during testing.
pyautogui.FAILSAFE = False
pyautogui.PAUSE    = 0.1   # Small delay between pyautogui actions


# =============================================================================
#  APP MANAGEMENT
# =============================================================================

def open_app(target: str) -> str:
    """Open an application by its friendly name."""
    target = target.lower().strip()

    # Direct match
    exe_path = config.APP_PATHS.get(target)

    # Fuzzy match — find first key that contains the target word
    if not exe_path:
        for key, path in config.APP_PATHS.items():
            if target in key or key in target:
                exe_path = path
                break

    if not exe_path:
        log.warning(f"App not found in dictionary: {target!r}")
        return f"I couldn't find {target} on your computer."

    try:
        # Handle ms-settings: protocol links
        if exe_path.startswith("ms-"):
            os.startfile(exe_path)
        else:
            subprocess.Popen(exe_path, shell=True)
        log.info(f"Opened: {exe_path}")
        return f"Opening {target}."
    except FileNotFoundError:
        log.error(f"Executable not found: {exe_path}")
        return f"I couldn't find {target} on your computer. The path may have changed."
    except Exception as exc:
        log.error(f"Failed to open {target}: {exc}")
        return f"I ran into a problem opening {target}."


def close_app(target: str) -> str:
    """Close a running application by name."""
    target_lower = target.lower().strip()
    killed = []

    for proc in psutil.process_iter(["pid", "name"]):
        try:
            proc_name = proc.info["name"].lower()
            if target_lower in proc_name or proc_name.replace(".exe", "") in target_lower:
                proc.terminate()
                killed.append(proc.info["name"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if killed:
        log.info(f"Closed: {killed}")
        return f"Closed {target}."
    else:
        log.warning(f"No process found matching: {target!r}")
        return f"I couldn't find {target} running on your PC."


# =============================================================================
#  SYSTEM POWER
# =============================================================================

def shutdown_pc() -> str:
    """Shut down the computer after a 5-second delay."""
    log.info("Shutdown initiated.")
    os.system("shutdown /s /t 5")
    return "Shutting down in 5 seconds. Goodbye."


def restart_pc() -> str:
    """Restart the computer after a 5-second delay."""
    log.info("Restart initiated.")
    os.system("shutdown /r /t 5")
    return "Restarting in 5 seconds."


def lock_pc() -> str:
    """Lock the Windows session immediately."""
    log.info("Locking workstation.")
    ctypes.windll.user32.LockWorkStation()
    return "Locking your screen."


def sleep_pc() -> str:
    """Put the computer to sleep."""
    log.info("Sleep initiated.")
    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    return "Going to sleep. Sweet dreams."


def cancel_shutdown() -> str:
    """Cancel a pending shutdown or restart."""
    os.system("shutdown /a")
    return "Shutdown cancelled."


# =============================================================================
#  MEDIA CONTROLS
# =============================================================================

def volume_up(steps: int = 5) -> str:
    """Increase system volume."""
    for _ in range(steps):
        pyautogui.press("volumeup")
    log.info(f"Volume up x{steps}")
    return "Volume increased."


def volume_down(steps: int = 5) -> str:
    """Decrease system volume."""
    for _ in range(steps):
        pyautogui.press("volumedown")
    log.info(f"Volume down x{steps}")
    return "Volume decreased."


def mute_volume() -> str:
    """Toggle mute."""
    pyautogui.press("volumemute")
    log.info("Mute toggled.")
    return "Audio muted."


# =============================================================================
#  SCREENSHOT
# =============================================================================

def take_screenshot() -> str:
    """Capture and save a screenshot to the Desktop with a timestamp."""
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename  = f"FRIDAY_screenshot_{timestamp}.png"

        # Try multiple possible Desktop locations (handles OneDrive Desktop)
        possible_desktops = [
            pathlib.Path.home() / "OneDrive" / "Desktop",
            pathlib.Path.home() / "Desktop",
            pathlib.Path(os.environ.get("USERPROFILE", "C:\\Users\\MAHADESH")) / "OneDrive" / "Desktop",
        ]
        desktop = next((p for p in possible_desktops if p.exists()), pathlib.Path.home())

        filepath   = desktop / filename
        screenshot = pyautogui.screenshot()
        screenshot.save(str(filepath))
        log.info(f"Screenshot saved: {filepath}")
        return f"Screenshot saved to your Desktop as {filename}"
    except Exception as exc:
        log.error(f"Screenshot failed: {exc}")
        return "I had trouble taking a screenshot."


# =============================================================================
#  DATE AND TIME
# =============================================================================

def tell_time() -> str:
    """Return the current time as a spoken string."""
    now = datetime.datetime.now()
    hour   = now.strftime("%I").lstrip("0") or "12"
    minute = now.strftime("%M")
    period = now.strftime("%p")
    if minute == "00":
        return f"It's {hour} o'clock {period}."
    return f"It's {hour}:{minute} {period}."


def tell_date() -> str:
    """Return today's date as a spoken string."""
    now = datetime.datetime.now()
    day_name  = now.strftime("%A")
    month     = now.strftime("%B")
    day       = now.day
    year      = now.year

    # Ordinal suffix
    suffix = "th"
    if day in (1, 21, 31):
        suffix = "st"
    elif day in (2, 22):
        suffix = "nd"
    elif day in (3, 23):
        suffix = "rd"

    return f"Today is {day_name}, {month} {day}{suffix}, {year}."


# =============================================================================
#  FILE SEARCH
# =============================================================================

def find_and_open_file(filename: str) -> str:
    """
    Search for a file by name across common directories and open it.
    Searches Documents → Downloads → Desktop → Music → Videos → Pictures → C: drive
    """
    filename = filename.strip()
    if not filename:
        return "I need a filename to search for."

    log.info(f"Searching for file: {filename!r}")

    # Search priority directories first
    for directory in config.FILE_SEARCH_DIRS:
        result = _search_dir(pathlib.Path(directory), filename)
        if result:
            return _open_found_file(result, filename)

    # Broad fallback search across C: drive (can be slow)
    log.info("Broadening search to C: drive…")
    try:
        result = _search_dir(pathlib.Path("C:\\"), filename, deep=True)
        if result:
            return _open_found_file(result, filename)
    except PermissionError:
        pass

    log.warning(f"File not found: {filename!r}")
    return f"I couldn't find a file named {filename} on your computer."


def _search_dir(directory: pathlib.Path, filename: str, deep: bool = False) -> pathlib.Path | None:
    """Search a directory for a filename match (case-insensitive)."""
    filename_lower = filename.lower()
    try:
        for match in directory.rglob(f"*{filename}*"):
            if filename_lower in match.name.lower():
                return match
    except (PermissionError, OSError):
        pass
    return None


def _open_found_file(path: pathlib.Path, filename: str) -> str:
    """Open a found file with its default application."""
    try:
        os.startfile(str(path))
        log.info(f"Opened file: {path}")
        return f"Found and opened {filename}."
    except Exception as exc:
        log.error(f"Failed to open file {path}: {exc}")
        return f"I found {filename} but couldn't open it."


# =============================================================================
#  QUICK SELF-TEST
# =============================================================================

if __name__ == "__main__":
    print("=== FRIDAY Controller Self-Test ===\n")

    print("[TEST] tell_time():", tell_time())
    print("[TEST] tell_date():", tell_date())

    print("\n[TEST] volume_up(2)  — you should hear volume increase")
    volume_up(2)

    print("[TEST] volume_down(2) — returning to original level")
    volume_down(2)

    print("\n[TEST] open_app('notepad') — Notepad should open")
    result = open_app("notepad")
    print("Result:", result)

    import time; time.sleep(2)

    print("\n[TEST] close_app('notepad') — Notepad should close")
    result = close_app("notepad")
    print("Result:", result)

    print("\n[TEST] take_screenshot() — screenshot saved to Desktop")
    result = take_screenshot()
    print("Result:", result)

    print("\nAll controller tests complete.")

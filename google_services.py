# =============================================================================
#  FRIDAY AI Assistant — google_services.py
#  Google integration: Search, YouTube, Maps, Weather, Gmail, Calendar
#  Supports both simple (no API key) and full Google Cloud API modes.
# =============================================================================

import os
import webbrowser
import logging
import urllib.parse

import config

logging.basicConfig(level=logging.INFO, format="[GOOGLE] %(message)s")
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
#  Google Cloud API token store (loaded lazily on first use)
# ---------------------------------------------------------------------------

_gmail_service    = None
_calendar_service = None
_SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar",
]


# =============================================================================
#  SIMPLE INTEGRATIONS (no API key needed)
# =============================================================================

def google_search(query: str) -> str:
    """Search Google and open the top result in the default browser."""
    if not query:
        return "What would you like me to search for?"

    try:
        from googlesearch import search
        log.info(f"Searching Google for: {query!r}")
        results = list(search(query, num_results=3, sleep_interval=1))
        if results:
            url = results[0]
            webbrowser.open(url)
            log.info(f"Opened: {url}")
            return f"Here's what I found for {query}."
        else:
            # Fallback: open google.com search directly
            _open_google_search(query)
            return f"Opened Google search for {query}."
    except ImportError:
        log.warning("googlesearch-python not installed. Opening browser directly.")
        _open_google_search(query)
        return f"Opened Google search for {query}."
    except Exception as exc:
        log.error(f"Google search error: {exc}")
        _open_google_search(query)
        return f"Opened Google search for {query}."


def _open_google_search(query: str):
    """Open a Google search URL directly in the browser."""
    encoded = urllib.parse.quote_plus(query)
    webbrowser.open(f"https://www.google.com/search?q={encoded}")


def open_youtube(query: str) -> str:
    """Open a YouTube search for the given query."""
    if not query:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube."
    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.youtube.com/results?search_query={encoded}"
    webbrowser.open(url)
    log.info(f"YouTube search: {url}")
    return f"Searching YouTube for {query}."


def get_weather(city: str) -> str:
    """Open a Google weather search for the given city."""
    if not city:
        city = "current location"
    query = f"weather in {city}"
    encoded = urllib.parse.quote_plus(query)
    webbrowser.open(f"https://www.google.com/search?q={encoded}")
    log.info(f"Weather search for: {city!r}")
    return f"Opening weather for {city}."


def open_google_maps(location: str) -> str:
    """Open Google Maps for a given location."""
    encoded = urllib.parse.quote_plus(location)
    webbrowser.open(f"https://www.google.com/maps/search/{encoded}")
    return f"Opening Google Maps for {location}."


def open_gmail() -> str:
    """Open Gmail in the browser."""
    if config.USE_GOOGLE_CLOUD_API and _gmail_service:
        return _read_latest_emails()
    webbrowser.open("https://mail.google.com")
    log.info("Opened Gmail in browser.")
    return "Opening your Gmail."


def open_calendar() -> str:
    """Open Google Calendar in the browser."""
    if config.USE_GOOGLE_CLOUD_API and _calendar_service:
        return _read_todays_events()
    webbrowser.open("https://calendar.google.com")
    log.info("Opened Google Calendar in browser.")
    return "Opening your Google Calendar."


def compose_email(to: str = "", subject: str = "", body: str = "") -> str:
    """Open Gmail compose window with optional pre-filled fields."""
    params = {}
    if to:      params["to"]      = to
    if subject: params["su"]      = subject
    if body:    params["body"]    = body

    query = urllib.parse.urlencode(params)
    url   = f"https://mail.google.com/mail/?view=cm&fs=1&{query}"
    webbrowser.open(url)
    return "Opening Gmail to compose a new email."


# =============================================================================
#  FULL GOOGLE CLOUD API (enabled when credentials.json is present)
# =============================================================================

def init_google_api():
    """
    Initialise the Gmail and Calendar Google API clients.
    Called at FRIDAY startup when USE_GOOGLE_CLOUD_API = True.
    A browser window will open on first run to request OAuth consent.
    After that, token.json is saved and no login is required again.
    """
    global _gmail_service, _calendar_service

    creds_path = os.path.join(os.path.dirname(__file__), "credentials.json")
    token_path = os.path.join(os.path.dirname(__file__), "token.json")

    if not os.path.isfile(creds_path):
        log.warning("credentials.json not found — Google Cloud API disabled.")
        return

    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        creds = None

        if os.path.isfile(token_path):
            creds = Credentials.from_authorized_user_file(token_path, _SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(creds_path, _SCOPES)
                creds = flow.run_local_server(port=0)
            with open(token_path, "w") as f:
                f.write(creds.to_json())

        _gmail_service    = build("gmail",    "v1",  credentials=creds)
        _calendar_service = build("calendar", "v3",  credentials=creds)
        log.info("Google Cloud API (Gmail + Calendar) initialised.")

    except ImportError:
        log.warning("Google API client libraries not installed. Run:")
        log.warning("  pip install google-api-python-client google-auth-oauthlib google-auth-httplib2")
    except Exception as exc:
        log.error(f"Google API init failed: {exc}")


def _read_latest_emails(max_results: int = 3) -> str:
    """Read the latest unread emails via Gmail API and return a summary."""
    try:
        results = _gmail_service.users().messages().list(
            userId="me", q="is:unread", maxResults=max_results
        ).execute()

        messages = results.get("messages", [])
        if not messages:
            return "You have no unread emails."

        summaries = []
        for msg_ref in messages:
            msg = _gmail_service.users().messages().get(
                userId="me", id=msg_ref["id"], format="metadata",
                metadataHeaders=["From", "Subject"]
            ).execute()
            headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            sender  = headers.get("From", "Unknown sender")
            subject = headers.get("Subject", "(No subject)")
            summaries.append(f"{sender}: {subject}")

        count = len(summaries)
        reply = f"You have {count} unread email{'s' if count != 1 else ''}. "
        reply += " | ".join(summaries[:2])
        return reply

    except Exception as exc:
        log.error(f"Failed to read emails: {exc}")
        webbrowser.open("https://mail.google.com")
        return "I had trouble reading your emails. Opening Gmail instead."


def _read_todays_events() -> str:
    """Read today's Google Calendar events and return a summary."""
    import datetime

    try:
        now       = datetime.datetime.utcnow().isoformat() + "Z"
        end_of_day = (datetime.datetime.utcnow().replace(
            hour=23, minute=59, second=59
        )).isoformat() + "Z"

        events_result = _calendar_service.events().list(
            calendarId="primary",
            timeMin=now,
            timeMax=end_of_day,
            maxResults=5,
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        events = events_result.get("items", [])
        if not events:
            return "You have no events scheduled for today."

        summaries = []
        for event in events:
            start   = event["start"].get("dateTime", event["start"].get("date", ""))
            summary = event.get("summary", "Unnamed event")
            if "T" in start:
                time_str = datetime.datetime.fromisoformat(
                    start.replace("Z", "+00:00")
                ).strftime("%I:%M %p")
                summaries.append(f"{summary} at {time_str}")
            else:
                summaries.append(summary)

        count = len(summaries)
        reply = f"You have {count} event{'s' if count != 1 else ''} today: "
        reply += "; ".join(summaries)
        return reply

    except Exception as exc:
        log.error(f"Failed to read calendar: {exc}")
        webbrowser.open("https://calendar.google.com")
        return "I had trouble reading your calendar. Opening it instead."


def create_calendar_event(title: str, date_str: str = "", time_str: str = "") -> str:
    """Create a Google Calendar event."""
    if not _calendar_service:
        open_calendar()
        return "Opening Google Calendar — I can't create events without API access."

    try:
        import datetime
        start_dt = datetime.datetime.now() + datetime.timedelta(hours=1)
        end_dt   = start_dt + datetime.timedelta(hours=1)

        event = {
            "summary": title,
            "start":   {"dateTime": start_dt.isoformat(), "timeZone": "UTC"},
            "end":     {"dateTime": end_dt.isoformat(),   "timeZone": "UTC"},
        }
        _calendar_service.events().insert(calendarId="primary", body=event).execute()
        return f"Created a calendar event: {title}."

    except Exception as exc:
        log.error(f"Failed to create calendar event: {exc}")
        return "I had trouble creating the calendar event."


# =============================================================================
#  QUICK SELF-TEST
# =============================================================================

if __name__ == "__main__":
    print("=== FRIDAY Google Services Self-Test ===\n")

    print("[TEST] google_search('Python programming tips')")
    result = google_search("Python programming tips")
    print("Result:", result)

    import time; time.sleep(1)

    print("\n[TEST] get_weather('London')")
    result = get_weather("London")
    print("Result:", result)

    import time; time.sleep(1)

    print("\n[TEST] open_youtube('lo-fi music')")
    result = open_youtube("lo-fi music")
    print("Result:", result)

    print("\nGoogle services tests complete.")

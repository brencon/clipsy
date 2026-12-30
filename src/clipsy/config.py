import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("CLIPSY_DATA_DIR", Path.home() / ".local" / "share" / "clipsy"))
DB_PATH = DATA_DIR / "clipsy.db"
IMAGE_DIR = DATA_DIR / "images"
LOG_PATH = DATA_DIR / "clipsy.log"

POLL_INTERVAL = 0.5  # seconds between clipboard checks
ACCESSIBILITY_CHECK_INTERVAL = 10  # seconds between Accessibility permission re-checks
FLASH_SECONDS = 1.5  # seconds a confirmation stays next to the menu bar icon
MAX_ENTRIES = 500  # auto-purge threshold
MAX_TEXT_SIZE = 1_000_000  # 1MB text limit
MAX_IMAGE_SIZE = 25_000_000  # 25MB image limit: full-screen screenshots on high-resolution displays run 12-14MB
PREVIEW_LENGTH = 60  # characters shown in menu item
def _parse_menu_display_count() -> int:
    raw = os.environ.get("CLIPSY_MENU_DISPLAY_COUNT")
    if raw is None:
        return 10
    try:
        value = int(raw)
    except ValueError:
        return 10
    return max(5, min(50, value))


MENU_DISPLAY_COUNT = _parse_menu_display_count()
THUMBNAIL_SIZE = (32, 32)  # pixels, for menu icon display
REDACT_SENSITIVE = True  # mask sensitive data in preview (API keys, passwords, etc.)
MAX_PINNED_ENTRIES = 5  # maximum number of pinned entries allowed


def _parse_auto_paste() -> bool:
    raw = os.environ.get("CLIPSY_AUTO_PASTE")
    if raw is None:
        return True
    return raw.lower() in ("1", "true", "yes", "on")


AUTO_PASTE = _parse_auto_paste()

# Settings `clipsy` copies from the installing shell into the LaunchAgent, which otherwise starts with no environment.
# CLIPSY_DATA_DIR stays out: launchd's log path is fixed to the default folder, so moving the data would split the log.
SERVICE_SETTINGS = ("CLIPSY_AUTO_PASTE", "CLIPSY_MENU_DISPLAY_COUNT")

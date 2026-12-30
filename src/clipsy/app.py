import logging
import threading
import time
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import rumps

from clipsy import __version__
from clipsy.config import ACCESSIBILITY_CHECK_INTERVAL, AUTO_PASTE, DB_PATH, FLASH_SECONDS, MAX_PINNED_ENTRIES, MENU_DISPLAY_COUNT, POLL_INTERVAL, REDACT_SENSITIVE, THUMBNAIL_SIZE
from clipsy.models import ClipboardEntry, ContentType
from clipsy.monitor import ClipboardMonitor
from clipsy.storage import StorageManager
from clipsy.utils import create_thumbnail, ensure_dirs, is_accessibility_trusted, simulate_paste, thumbnail_path_for

logger = logging.getLogger(__name__)

APP_TITLE = "✂️"
ENTRY_KEY_PREFIX = "clipsy_entry_"
NEEDS_ACCESSIBILITY = "needs Accessibility permission"
AUTO_PASTE_SETTING = "auto_paste"


@dataclass
class MenuItemSpec:
    """Specification for a menu item, separating logic from rumps rendering."""

    title: str
    callback: Callable | None = None
    icon: str | None = None
    dimensions: tuple[int, int] | None = None
    template: bool | None = None
    entry_id: int | None = None
    is_submenu: bool = False
    children: list["MenuItemSpec"] | None = None


class ClipsyApp(rumps.App):
    def __init__(self):
        super().__init__("Clipsy", title=APP_TITLE, quit_button=None)
        self._init_app()

    def _init_app(self) -> None:
        """Initialize app components. Separated for testability."""
        ensure_dirs()
        self._storage = StorageManager(DB_PATH)
        self._monitor = ClipboardMonitor(self._storage, on_change=self._refresh_menu, on_notice=self._flash)
        self._entry_ids: dict[str, int] = {}
        # A choice made in the menu outlasts restarts; CLIPSY_AUTO_PASTE only sets the value before the first one
        saved = self._storage.get_setting(AUTO_PASTE_SETTING)
        self._auto_paste = AUTO_PASTE if saved is None else saved == "on"
        self._flash_until: float | None = None
        self._log_auto_paste_permission()
        self._build_menu()

    def _log_auto_paste_permission(self) -> None:
        trusted = is_accessibility_trusted()
        self._accessibility_trusted = trusted
        status = {True: "granted", False: "missing", None: "unknown"}[trusted]
        if self._auto_paste and trusted is False:
            logger.warning("Auto-paste is on but Accessibility permission is missing; clicks will copy only")
        else:
            logger.info("Auto-paste %s; Accessibility permission %s", "on" if self._auto_paste else "off", status)

    def _build_menu(self, compute_specs: Callable[[], list[MenuItemSpec | None]] | None = None) -> None:
        """Rebuild the menu from computed specifications (the main menu unless given another)."""
        self.menu.clear()
        self._entry_ids.clear()
        specs = (compute_specs or self._compute_menu_specs)()
        self._render_menu_specs(specs)

    def _compute_menu_specs(self) -> list[MenuItemSpec | None]:
        """Compute menu item specifications. Pure logic, no rumps dependency."""
        specs: list[MenuItemSpec | None] = [
            MenuItemSpec(f"Clipsy v{__version__} - Clipboard History"),
            None,  # separator
            MenuItemSpec("Search...", callback=self._on_search),
            None,  # separator
        ]

        pinned_entries = self._storage.get_pinned()
        if pinned_entries:
            pinned_children = [self._compute_entry_spec(e) for e in pinned_entries]
            pinned_children.append(None)  # separator
            pinned_children.append(MenuItemSpec("Clear Pinned", callback=self._on_clear_pinned))
            specs.append(MenuItemSpec("📌 Pinned", is_submenu=True, children=pinned_children))
            specs.append(None)  # separator

        entries = self._storage.get_recent_unpinned(limit=MENU_DISPLAY_COUNT)

        if not entries and not pinned_entries:
            specs.append(MenuItemSpec("(No clipboard history)"))
        else:
            for entry in entries:
                specs.append(self._compute_entry_spec(entry))

        auto_paste_label = "Auto-Paste: On" if self._auto_paste else "Auto-Paste: Off"
        if self._auto_paste and self._accessibility_trusted is False:
            auto_paste_label = f"Auto-Paste: On ({NEEDS_ACCESSIBILITY})"
        specs.extend([
            None,  # separator
            MenuItemSpec(auto_paste_label, callback=self._on_toggle_auto_paste),
            None,  # separator
            MenuItemSpec("Clear History", callback=self._on_clear),
            None,  # separator
            MenuItemSpec("Support Clipsy", callback=self._on_support),
            None,  # separator
            MenuItemSpec("Quit Clipsy", callback=self._on_quit),
        ])

        return specs

    def _compute_entry_spec(self, entry: ClipboardEntry) -> MenuItemSpec:
        """Compute menu item spec for a clipboard entry."""
        key = f"{ENTRY_KEY_PREFIX}{entry.id}"
        self._entry_ids[key] = entry.id
        display_text = self._get_display_preview(entry)

        spec = MenuItemSpec(
            title=display_text,
            callback=self._on_entry_click,
            entry_id=entry.id,
        )

        if entry.content_type == ContentType.IMAGE:
            thumb_path = self._ensure_thumbnail(entry)
            if thumb_path:
                spec.icon = thumb_path
                spec.dimensions = (32, 32)
                spec.template = False

        return spec

    def _render_menu_specs(self, specs: list[MenuItemSpec | None]) -> None:
        """Render menu item specifications to actual rumps MenuItems."""
        items = []
        for spec in specs:
            items.append(self._render_single_spec(spec))
        self.menu = items

    def _render_single_spec(self, spec: MenuItemSpec | None) -> rumps.MenuItem | None:
        """Render a single menu item specification."""
        if spec is None:
            return None

        if spec.is_submenu and spec.children:
            submenu = rumps.MenuItem(spec.title)
            for child in spec.children:
                child_item = self._render_single_spec(child)
                if child_item is None:
                    submenu.add(None)
                else:
                    submenu.add(child_item)
            return submenu

        kwargs = {"callback": spec.callback}
        if spec.icon:
            kwargs["icon"] = spec.icon
        if spec.dimensions:
            kwargs["dimensions"] = spec.dimensions
        if spec.template is not None:
            kwargs["template"] = spec.template

        item = rumps.MenuItem(spec.title, **kwargs)

        if spec.entry_id is not None:
            item._id = f"{ENTRY_KEY_PREFIX}{spec.entry_id}"

        return item

    def _get_display_preview(self, entry: ClipboardEntry) -> str:
        """Get the display preview for an entry, masking sensitive data if enabled."""
        if REDACT_SENSITIVE and entry.is_sensitive and entry.masked_preview:
            return f"🔒 {entry.masked_preview}"
        return entry.preview

    def _ensure_thumbnail(self, entry: ClipboardEntry) -> str | None:
        """Ensure a thumbnail exists for an image entry, generating if needed."""
        if entry.thumbnail_path:
            return entry.thumbnail_path

        if not entry.image_path:
            return None

        image_path = Path(entry.image_path)
        if not image_path.exists():
            return None

        thumb_path = thumbnail_path_for(image_path)

        if thumb_path.exists() or create_thumbnail(str(image_path), str(thumb_path), THUMBNAIL_SIZE):
            self._storage.update_thumbnail_path(entry.id, str(thumb_path))
            return str(thumb_path)

        return None

    def _refresh_menu(self) -> None:
        self._build_menu()

    @rumps.timer(POLL_INTERVAL)
    def _poll_clipboard(self, _sender) -> None:
        self._monitor.check_clipboard()
        self._end_flash_if_due()

    def _flash(self, text: str) -> None:
        """Show a short confirmation next to the menu bar icon; the clipboard poll restores the icon."""
        self.title = f"{APP_TITLE} {text}"
        self._flash_until = time.monotonic() + FLASH_SECONDS

    def _end_flash_if_due(self) -> None:
        if self._flash_until is not None and time.monotonic() >= self._flash_until:
            self._flash_until = None
            self.title = APP_TITLE

    @rumps.timer(ACCESSIBILITY_CHECK_INTERVAL)
    def _recheck_accessibility(self, _sender) -> None:
        """Pick up a permission granted or revoked while running, without a restart."""
        trusted = is_accessibility_trusted()
        if trusted is None or trusted == self._accessibility_trusted:
            return
        self._accessibility_trusted = trusted
        logger.info("Accessibility permission is now %s", "granted" if trusted else "missing")
        self._refresh_menu()

    def _on_entry_click(self, sender) -> None:
        entry_id = self._entry_ids.get(getattr(sender, "_id", ""))
        if entry_id is None:
            return

        entry = self._storage.get_entry(entry_id)
        if entry is None:
            return

        # Check if Option key is held (for pin toggle)
        try:
            from AppKit import NSAlternateKeyMask, NSEvent

            modifier_flags = NSEvent.modifierFlags()
            if modifier_flags & NSAlternateKeyMask:
                self._on_pin_toggle(entry)
                return
        except Exception:
            pass  # If we can't check modifiers, proceed with normal copy

        try:
            copied = self._write_to_pasteboard(entry)
            if copied:
                self._storage.update_timestamp(entry_id)
                self._refresh_menu()
                if self._auto_paste and self._accessibility_trusted is not False:
                    threading.Timer(0.05, simulate_paste).start()
                elif self._auto_paste:
                    logger.warning("Auto-paste skipped: Accessibility permission is missing")
                    self._flash("Copied only")
                else:
                    self._flash("Copied")
        except Exception:
            logger.exception("Error copying entry to clipboard")

    def _write_to_pasteboard(self, entry: ClipboardEntry) -> bool:
        """Put an entry back on the clipboard with its rich formats. Returns False if it had nothing to copy."""
        from AppKit import NSFilenamesPboardType, NSPasteboard, NSPasteboardTypePNG, NSPasteboardTypeString, NSPasteboardTypeTIFF
        from Foundation import NSData

        pb = NSPasteboard.generalPasteboard()
        if entry.content_type == ContentType.FILE and entry.text_content:
            # Files still on disk go back as files (Finder pastes them); the paths also stay as text
            existing = [p for p in entry.text_content.split("\n") if Path(p).exists()]
            if existing:
                pb.declareTypes_owner_([NSFilenamesPboardType, NSPasteboardTypeString], None)
                pb.setPropertyList_forType_(existing, NSFilenamesPboardType)
            else:
                pb.clearContents()
            pb.setString_forType_(entry.text_content, NSPasteboardTypeString)
        elif entry.content_type == ContentType.TEXT and entry.text_content:
            pb.clearContents()
            pb.setString_forType_(entry.text_content, NSPasteboardTypeString)
            for raw, pb_type in ((entry.rtf_data, "public.rtf"), (entry.html_data, "public.html")):
                if raw:
                    ns_data = NSData.dataWithBytes_length_(raw, len(raw))
                    if ns_data:
                        pb.setData_forType_(ns_data, pb_type)
        elif entry.content_type == ContentType.IMAGE and entry.image_path:
            img_data = NSData.dataWithContentsOfFile_(entry.image_path)
            if not img_data:
                return False
            # The monitor stores an image as .tiff when the copying app offered no PNG
            img_type = NSPasteboardTypeTIFF if Path(entry.image_path).suffix == ".tiff" else NSPasteboardTypePNG
            pb.clearContents()
            pb.setData_forType_(img_data, img_type)
        else:
            return False
        self._monitor.sync_change_count()
        return True

    def _on_pin_toggle(self, entry: ClipboardEntry) -> None:
        """Toggle pin status for an entry."""
        if entry.pinned:
            self._storage.toggle_pin(entry.id)
            self._flash("Unpinned")
        else:
            if entry.is_sensitive:
                self._flash("Not pinned: sensitive")
                return

            if self._storage.count_pinned() >= MAX_PINNED_ENTRIES:
                self._flash(f"Pin limit: {MAX_PINNED_ENTRIES}")
                return

            self._storage.toggle_pin(entry.id)
            self._flash("Pinned")

        self._refresh_menu()

    def _on_clear_pinned(self, _sender) -> None:
        """Clear all pinned entries."""
        self._storage.clear_pinned()
        self._refresh_menu()

    def _on_search(self, _sender) -> None:
        response = rumps.Window(
            message="Search clipboard history:",
            title="Clipsy Search",
            default_text="",
            ok="Search",
            cancel="Cancel",
            dimensions=(300, 24),
        ).run()

        if response.clicked and response.text.strip():
            query = response.text.strip()
            results = self._storage.search(query, limit=MENU_DISPLAY_COUNT)

            if not results:
                rumps.alert("Clipsy Search", f'No results for "{query}"')
                return

            self._build_menu(lambda: self._compute_search_results_specs(query, results))

    def _compute_search_results_specs(self, query: str, results: list[ClipboardEntry]) -> list[MenuItemSpec | None]:
        """Compute menu specs for search results."""
        specs: list[MenuItemSpec | None] = [
            MenuItemSpec(f'Search: "{query}" ({len(results)} results)'),
            None,
            MenuItemSpec("Show All", callback=lambda _: self._refresh_menu()),
            None,
        ]

        for entry in results:
            specs.append(self._compute_entry_spec(entry))

        specs.extend([
            None,
            MenuItemSpec("Quit Clipsy", callback=self._on_quit),
        ])

        return specs

    def _on_toggle_auto_paste(self, _sender) -> None:
        self._auto_paste = not self._auto_paste
        self._storage.set_setting(AUTO_PASTE_SETTING, "on" if self._auto_paste else "off")
        self._refresh_menu()

    def _on_clear(self, _sender) -> None:
        if rumps.alert("Clipsy", "Clear history? Pinned entries are kept.", ok="Clear", cancel="Cancel"):
            self._storage.clear_history()
            self._refresh_menu()

    def _on_support(self, _sender) -> None:
        webbrowser.open("https://github.com/sponsors/brencon")

    def _on_quit(self, _sender) -> None:
        logger.info("Quit requested from menu")
        self._storage.close()
        rumps.quit_application()

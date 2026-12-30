import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from AppKit import NSPasteboard, NSPasteboardTypePNG, NSPasteboardTypeTIFF, NSPasteboardTypeString, NSFilenamesPboardType

try:
    from AppKit import NSPasteboardTypeRTF
except ImportError:
    NSPasteboardTypeRTF = "public.rtf"

try:
    from AppKit import NSPasteboardTypeHTML
except ImportError:
    NSPasteboardTypeHTML = "public.html"

from clipsy.config import IMAGE_DIR, MAX_IMAGE_SIZE, MAX_TEXT_SIZE, PREVIEW_LENGTH, REDACT_SENSITIVE, THUMBNAIL_SIZE
from clipsy.models import ClipboardEntry, ContentType
from clipsy.redact import detect_sensitive, mask_text
from clipsy.storage import StorageManager
from clipsy.utils import compute_hash, create_thumbnail, ensure_dirs, get_image_dimensions, thumbnail_path_for, truncate_text

logger = logging.getLogger(__name__)


class ClipboardMonitor:
    def __init__(
        self,
        storage: StorageManager,
        on_change: Callable[[], None] | None = None,
        on_notice: Callable[[str], None] | None = None,
    ):
        self._storage = storage
        self._on_change = on_change
        self._on_notice = on_notice
        self._skipped_large_image = False
        self._pasteboard = NSPasteboard.generalPasteboard()
        self._last_change_count = self._pasteboard.changeCount()
        ensure_dirs()

    def check_clipboard(self) -> bool:
        current_count = self._pasteboard.changeCount()
        if current_count == self._last_change_count:
            return False

        self._last_change_count = current_count

        try:
            self._skipped_large_image = False
            entry = self._read_clipboard()
            if entry is None:
                if self._skipped_large_image and self._on_notice:
                    self._on_notice("Image too large")
                return False

            existing = self._storage.find_by_hash(entry.content_hash, entry.content_type)
            if existing:
                self._storage.update_timestamp(existing.id)
                # Redaction rules change between releases; a fresh copy is re-judged by the current ones
                if (existing.is_sensitive, existing.masked_preview) != (entry.is_sensitive, entry.masked_preview):
                    self._storage.update_sensitivity(existing.id, entry.is_sensitive, entry.masked_preview)
            else:
                self._storage.add_entry(entry)
                self._storage.purge_old()

            if self._on_change:
                self._on_change()
            return True
        except Exception:
            logger.exception("Error reading clipboard")
            return False

    def sync_change_count(self) -> None:
        self._last_change_count = self._pasteboard.changeCount()

    def _read_clipboard(self) -> ClipboardEntry | None:
        types = self._pasteboard.types()
        if types is None:
            return None

        # Finder offers a copied file's name as text and its icon as an image, so files are read first
        if NSFilenamesPboardType in types:
            entry = self._read_files()
            if entry:
                return entry

        if NSPasteboardTypeString in types:
            entry = self._read_text(types)
            if entry:
                return entry

        for img_type in (NSPasteboardTypePNG, NSPasteboardTypeTIFF):
            if img_type in types:
                entry = self._read_image(img_type)
                if entry:
                    return entry

        return None

    def _read_text(self, types) -> ClipboardEntry | None:
        text = self._pasteboard.stringForType_(NSPasteboardTypeString)
        if not text:
            return None

        text_bytes = text.encode("utf-8")
        if len(text_bytes) > MAX_TEXT_SIZE:
            return None

        content_hash = compute_hash(text_bytes)
        preview = truncate_text(text, PREVIEW_LENGTH)

        rtf_data = None
        html_data = None
        if NSPasteboardTypeRTF in types:
            data = self._pasteboard.dataForType_(NSPasteboardTypeRTF)
            if data:
                rtf_data = bytes(data)
        if NSPasteboardTypeHTML in types:
            data = self._pasteboard.dataForType_(NSPasteboardTypeHTML)
            if data:
                html_data = bytes(data)

        is_sensitive = False
        masked_preview = None
        if REDACT_SENSITIVE:
            matches = detect_sensitive(text)
            if matches:
                is_sensitive = True
                masked_preview = truncate_text(mask_text(text, matches), PREVIEW_LENGTH)

        return ClipboardEntry(
            id=None,
            content_type=ContentType.TEXT,
            text_content=text,
            image_path=None,
            preview=preview,
            content_hash=content_hash,
            byte_size=len(text_bytes),
            created_at=datetime.now(),
            is_sensitive=is_sensitive,
            masked_preview=masked_preview,
            rtf_data=rtf_data,
            html_data=html_data,
        )

    def _read_image(self, img_type) -> ClipboardEntry | None:
        data = self._pasteboard.dataForType_(img_type)
        if data is None:
            return None

        img_bytes = bytes(data)
        if len(img_bytes) > MAX_IMAGE_SIZE:
            logger.warning("Image too large (%d bytes), skipping", len(img_bytes))
            self._skipped_large_image = True
            return None

        content_hash = compute_hash(img_bytes)
        is_png = img_type == NSPasteboardTypePNG
        image_path, thumbnail_path = self._save_image(img_bytes, content_hash, is_png)
        width, height = get_image_dimensions(img_bytes)
        preview = f"[Image: {width}x{height}]" if width > 0 else "[Image]"

        return ClipboardEntry(
            id=None,
            content_type=ContentType.IMAGE,
            text_content=None,
            image_path=str(image_path),
            preview=preview,
            content_hash=content_hash,
            byte_size=len(img_bytes),
            created_at=datetime.now(),
            thumbnail_path=str(thumbnail_path) if thumbnail_path else None,
        )

    def _read_files(self) -> ClipboardEntry | None:
        filenames = self._pasteboard.propertyListForType_(NSFilenamesPboardType)
        if not filenames:
            return None

        file_list = list(filenames)
        text = "\n".join(file_list)
        content_hash = compute_hash(text)

        if len(file_list) == 1:
            preview = truncate_text(Path(file_list[0]).name, PREVIEW_LENGTH)
        else:
            preview = truncate_text(f"{len(file_list)} files: {Path(file_list[0]).name}, ...", PREVIEW_LENGTH)

        return ClipboardEntry(
            id=None,
            content_type=ContentType.FILE,
            text_content=text,
            image_path=None,
            preview=preview,
            content_hash=content_hash,
            byte_size=len(text.encode("utf-8")),
            created_at=datetime.now(),
        )

    def _save_image(self, img_bytes: bytes, content_hash: str, is_png: bool) -> tuple[Path, Path | None]:
        ext = ".png" if is_png else ".tiff"
        filename = content_hash[:12] + ext
        path = IMAGE_DIR / filename
        if not path.exists():
            path.write_bytes(img_bytes)

        thumb_path = thumbnail_path_for(path)
        if not thumb_path.exists():
            if create_thumbnail(str(path), str(thumb_path), THUMBNAIL_SIZE):
                return path, thumb_path
            else:
                return path, None
        return path, thumb_path

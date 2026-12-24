import hashlib
import logging
import struct
from pathlib import Path

from clipsy.config import DATA_DIR, IMAGE_DIR

logger = logging.getLogger(__name__)

# kVK_ANSI_V from Carbon's HIToolbox Events.h; pyobjc's Quartz does not export virtual key codes.
V_KEY_CODE = 9

APPLICATION_SERVICES = "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"


def compute_hash(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def truncate_text(text: str, max_len: int) -> str:
    single_line = " ".join(text.split())
    if len(single_line) <= max_len:
        return single_line
    return single_line[: max_len - 3] + "..."


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)


def thumbnail_path_for(image_path: str | Path) -> Path:
    """Where the menu thumbnail for a stored image lives: beside the image."""
    image_path = Path(image_path)
    return image_path.with_name(f"{image_path.stem}_thumb.png")


def get_image_dimensions(png_bytes: bytes) -> tuple[int, int]:
    if len(png_bytes) < 24 or png_bytes[:8] != b"\x89PNG\r\n\x1a\n":
        return (0, 0)
    width = struct.unpack(">I", png_bytes[16:20])[0]
    height = struct.unpack(">I", png_bytes[20:24])[0]
    return (width, height)


def create_thumbnail(image_path: str, thumb_path: str, size: tuple[int, int] = (32, 32)) -> bool:
    """Create a thumbnail from an image file using native NSImage.

    Args:
        image_path: Path to the source image
        thumb_path: Path to save the thumbnail
        size: Target size in pixels (width, height)

    Returns:
        True if thumbnail was created successfully, False otherwise
    """
    try:
        from AppKit import NSBitmapImageFileTypePNG, NSBitmapImageRep, NSGraphicsContext, NSImage, NSImageInterpolationHigh

        original = NSImage.alloc().initWithContentsOfFile_(image_path)
        if not original:
            return False

        resized = NSImage.alloc().initWithSize_(size)
        resized.lockFocus()
        NSGraphicsContext.currentContext().setImageInterpolation_(NSImageInterpolationHigh)
        original.drawInRect_(((0, 0), size))
        resized.unlockFocus()

        tiff_data = resized.TIFFRepresentation()
        if not tiff_data:
            return False

        bitmap_rep = NSBitmapImageRep.imageRepWithData_(tiff_data)
        if not bitmap_rep:
            return False

        png_data = bitmap_rep.representationUsingType_properties_(NSBitmapImageFileTypePNG, None)
        if not png_data:
            return False

        return bool(png_data.writeToFile_atomically_(thumb_path, True))
    except Exception:
        logger.exception("Could not create thumbnail for %s", image_path)
        return False


def simulate_paste() -> bool:
    try:
        from Quartz import (
            CGEventCreateKeyboardEvent,
            CGEventPost,
            CGEventSetFlags,
            kCGEventFlagMaskCommand,
            kCGHIDEventTap,
        )

        event_down = CGEventCreateKeyboardEvent(None, V_KEY_CODE, True)
        CGEventSetFlags(event_down, kCGEventFlagMaskCommand)
        CGEventPost(kCGHIDEventTap, event_down)

        event_up = CGEventCreateKeyboardEvent(None, V_KEY_CODE, False)
        CGEventSetFlags(event_up, kCGEventFlagMaskCommand)
        CGEventPost(kCGHIDEventTap, event_up)
        return True
    except Exception:
        logger.exception("Could not simulate Cmd+V")
        return False


def is_accessibility_trusted() -> bool | None:
    """Whether this process may post keyboard events; None if it cannot be determined.

    Without Accessibility permission macOS drops the simulated Cmd+V silently.
    """
    try:
        import ctypes

        lib = ctypes.cdll.LoadLibrary(APPLICATION_SERVICES)
        lib.AXIsProcessTrusted.restype = ctypes.c_bool
        return bool(lib.AXIsProcessTrusted())
    except Exception:
        return None

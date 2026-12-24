import logging
import struct
from unittest.mock import MagicMock, patch

import pytest

from clipsy.utils import (
    APPLICATION_SERVICES,
    compute_hash,
    create_thumbnail,
    ensure_dirs,
    get_image_dimensions,
    is_accessibility_trusted,
    simulate_paste,
    thumbnail_path_for,
    truncate_text,
)


class TestComputeHash:
    def test_string_input(self):
        h = compute_hash("hello")
        assert isinstance(h, str)
        assert len(h) == 64  # SHA-256 hex digest

    def test_bytes_input(self):
        h = compute_hash(b"hello")
        assert isinstance(h, str)
        assert len(h) == 64

    def test_same_content_same_hash(self):
        assert compute_hash("test") == compute_hash("test")

    def test_different_content_different_hash(self):
        assert compute_hash("abc") != compute_hash("xyz")

    def test_string_and_bytes_same_hash(self):
        assert compute_hash("hello") == compute_hash(b"hello")


class TestTruncateText:
    def test_short_text_unchanged(self):
        assert truncate_text("hello", 60) == "hello"

    def test_long_text_truncated(self):
        result = truncate_text("a" * 100, 60)
        assert len(result) == 60
        assert result.endswith("...")

    def test_multiline_collapsed(self):
        result = truncate_text("hello\nworld\nfoo", 60)
        assert "\n" not in result
        assert result == "hello world foo"

    def test_exact_length_not_truncated(self):
        text = "a" * 60
        assert truncate_text(text, 60) == text

    def test_whitespace_normalized(self):
        result = truncate_text("  hello   world  ", 60)
        assert result == "hello world"


class TestGetImageDimensions:
    def test_valid_png(self):
        header = b"\x89PNG\r\n\x1a\n"
        ihdr_type = b"\x00\x00\x00\rIHDR"
        width = struct.pack(">I", 1920)
        height = struct.pack(">I", 1080)
        png_bytes = header + ihdr_type + width + height + b"\x00" * 100
        w, h = get_image_dimensions(png_bytes)
        assert w == 1920
        assert h == 1080

    def test_invalid_data(self):
        assert get_image_dimensions(b"not a png") == (0, 0)

    def test_too_short(self):
        assert get_image_dimensions(b"\x89PNG") == (0, 0)

    def test_empty(self):
        assert get_image_dimensions(b"") == (0, 0)


class TestEnsureDirs:
    def test_creates_directories(self, tmp_path):
        data_dir = tmp_path / "data"
        image_dir = data_dir / "images"

        with patch("clipsy.utils.DATA_DIR", data_dir), patch("clipsy.utils.IMAGE_DIR", image_dir):
            ensure_dirs()

        assert data_dir.exists()
        assert image_dir.exists()

    def test_idempotent(self, tmp_path):
        data_dir = tmp_path / "data"
        image_dir = data_dir / "images"

        with patch("clipsy.utils.DATA_DIR", data_dir), patch("clipsy.utils.IMAGE_DIR", image_dir):
            ensure_dirs()
            ensure_dirs()  # Should not raise

        assert data_dir.exists()
        assert image_dir.exists()


class TestCreateThumbnail:
    def test_nonexistent_file_returns_false(self, tmp_path):
        result = create_thumbnail(
            str(tmp_path / "nonexistent.png"),
            str(tmp_path / "thumb.png"),
        )
        assert result is False

    def test_invalid_image_returns_false(self, tmp_path):
        # Create a file with invalid image data
        invalid_file = tmp_path / "invalid.png"
        invalid_file.write_bytes(b"not a valid image")

        result = create_thumbnail(
            str(invalid_file),
            str(tmp_path / "thumb.png"),
        )
        assert result is False

    def test_valid_png_creates_thumbnail(self, tmp_path):
        """Test that a valid PNG creates a thumbnail."""
        # Create a minimal valid PNG (1x1 red pixel)
        # PNG structure: signature + IHDR chunk + IDAT chunk + IEND chunk
        import zlib

        def create_minimal_png():
            signature = b"\x89PNG\r\n\x1a\n"

            # IHDR chunk (width=1, height=1, bit_depth=8, color_type=2=RGB)
            ihdr_data = b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00"
            ihdr_crc = zlib.crc32(b"IHDR" + ihdr_data) & 0xFFFFFFFF
            ihdr_chunk = b"\x00\x00\x00\x0d" + b"IHDR" + ihdr_data + ihdr_crc.to_bytes(4, "big")

            # IDAT chunk (1 pixel: filter byte + RGB)
            raw_data = b"\x00\xff\x00\x00"  # filter=0, R=255, G=0, B=0
            compressed = zlib.compress(raw_data)
            idat_crc = zlib.crc32(b"IDAT" + compressed) & 0xFFFFFFFF
            idat_chunk = len(compressed).to_bytes(4, "big") + b"IDAT" + compressed + idat_crc.to_bytes(4, "big")

            # IEND chunk
            iend_crc = zlib.crc32(b"IEND") & 0xFFFFFFFF
            iend_chunk = b"\x00\x00\x00\x00" + b"IEND" + iend_crc.to_bytes(4, "big")

            return signature + ihdr_chunk + idat_chunk + iend_chunk

        png_file = tmp_path / "test.png"
        thumb_file = tmp_path / "thumb.png"
        png_file.write_bytes(create_minimal_png())

        result = create_thumbnail(str(png_file), str(thumb_file), size=(16, 16))

        assert result is True
        assert thumb_file.exists()
        # Thumbnail should be a valid PNG
        thumb_data = thumb_file.read_bytes()
        assert thumb_data.startswith(b"\x89PNG")

    def test_tiff_representation_fails(self, tmp_path):
        mock_original = MagicMock()
        mock_resized = MagicMock()
        mock_resized.TIFFRepresentation.return_value = None

        mock_nsimage_cls = MagicMock()
        mock_nsimage_cls.alloc.return_value.initWithContentsOfFile_.return_value = mock_original
        mock_nsimage_cls.alloc.return_value.initWithSize_.return_value = mock_resized

        with patch.dict("sys.modules", {"AppKit": MagicMock(NSImage=mock_nsimage_cls)}):
            result = create_thumbnail("/fake.png", str(tmp_path / "thumb.png"))

        assert result is False

    def test_bitmap_rep_fails(self, tmp_path):
        mock_original = MagicMock()
        mock_resized = MagicMock()
        mock_resized.TIFFRepresentation.return_value = MagicMock()

        mock_nsimage_cls = MagicMock()
        mock_nsimage_cls.alloc.return_value.initWithContentsOfFile_.return_value = mock_original
        mock_nsimage_cls.alloc.return_value.initWithSize_.return_value = mock_resized

        mock_bitmap_cls = MagicMock()
        mock_bitmap_cls.imageRepWithData_.return_value = None

        with patch.dict("sys.modules", {"AppKit": MagicMock(NSImage=mock_nsimage_cls, NSBitmapImageRep=mock_bitmap_cls)}):
            result = create_thumbnail("/fake.png", str(tmp_path / "thumb.png"))

        assert result is False

    def test_png_data_fails(self, tmp_path):
        mock_original = MagicMock()
        mock_resized = MagicMock()
        mock_resized.TIFFRepresentation.return_value = MagicMock()

        mock_bitmap_rep = MagicMock()
        mock_bitmap_rep.representationUsingType_properties_.return_value = None

        mock_nsimage_cls = MagicMock()
        mock_nsimage_cls.alloc.return_value.initWithContentsOfFile_.return_value = mock_original
        mock_nsimage_cls.alloc.return_value.initWithSize_.return_value = mock_resized

        mock_bitmap_cls = MagicMock()
        mock_bitmap_cls.imageRepWithData_.return_value = mock_bitmap_rep

        with patch.dict("sys.modules", {"AppKit": MagicMock(NSImage=mock_nsimage_cls, NSBitmapImageRep=mock_bitmap_cls)}):
            result = create_thumbnail("/fake.png", str(tmp_path / "thumb.png"))

        assert result is False

    def test_exception_returns_false_and_is_logged(self, tmp_path, caplog):
        mock_original = MagicMock()
        mock_original.drawInRect_.side_effect = RuntimeError("boom")

        mock_nsimage_cls = MagicMock()
        mock_nsimage_cls.alloc.return_value.initWithContentsOfFile_.return_value = mock_original

        with patch.dict("sys.modules", {"AppKit": MagicMock(NSImage=mock_nsimage_cls)}), caplog.at_level(
            logging.ERROR, logger="clipsy.utils"
        ):
            result = create_thumbnail("/fake.png", str(tmp_path / "thumb.png"))

        assert result is False
        assert "Could not create thumbnail for /fake.png" in caplog.text


class TestSimulatePaste:
    def test_success_with_quartz(self):
        mock_quartz = MagicMock()
        with patch.dict("sys.modules", {"Quartz": mock_quartz}):
            result = simulate_paste()

        assert result is True
        assert mock_quartz.CGEventCreateKeyboardEvent.call_count == 2
        assert mock_quartz.CGEventSetFlags.call_count == 2
        assert mock_quartz.CGEventPost.call_count == 2

    def test_returns_false_when_quartz_unavailable(self):
        with patch.dict("sys.modules", {"Quartz": None}):
            result = simulate_paste()

        assert result is False

    def test_returns_false_on_exception_and_is_logged(self, caplog):
        mock_quartz = MagicMock()
        mock_quartz.CGEventCreateKeyboardEvent.side_effect = RuntimeError("boom")
        with patch.dict("sys.modules", {"Quartz": mock_quartz}), caplog.at_level(logging.ERROR, logger="clipsy.utils"):
            result = simulate_paste()

        assert result is False
        assert "Could not simulate Cmd+V" in caplog.text

    def test_uses_correct_keycode_for_v(self):
        mock_quartz = MagicMock()
        with patch.dict("sys.modules", {"Quartz": mock_quartz}):
            simulate_paste()

        calls = mock_quartz.CGEventCreateKeyboardEvent.call_args_list
        assert calls[0].args == (None, 9, True)   # key down
        assert calls[1].args == (None, 9, False)   # key up

    def test_posts_to_hid_event_tap(self):
        mock_quartz = MagicMock()
        with patch.dict("sys.modules", {"Quartz": mock_quartz}):
            simulate_paste()

        for call in mock_quartz.CGEventPost.call_args_list:
            assert call.args[0] == mock_quartz.kCGHIDEventTap


class TestIsAccessibilityTrusted:
    @pytest.mark.parametrize("value", [True, False])
    def test_returns_ax_is_process_trusted(self, value):
        lib = MagicMock()
        lib.AXIsProcessTrusted.return_value = value
        with patch("ctypes.cdll.LoadLibrary", return_value=lib) as load:
            assert is_accessibility_trusted() is value
        load.assert_called_once_with(APPLICATION_SERVICES)

    def test_returns_none_when_framework_cannot_load(self):
        with patch("ctypes.cdll.LoadLibrary", side_effect=OSError("missing")):
            assert is_accessibility_trusted() is None

    def test_real_call_returns_bool(self):
        assert is_accessibility_trusted() in (True, False)


class TestThumbnailPathFor:
    def test_beside_the_image(self, tmp_path):
        assert thumbnail_path_for(tmp_path / "abc123def456.png") == tmp_path / "abc123def456_thumb.png"

    def test_tiff_source_gets_png_thumbnail(self):
        assert str(thumbnail_path_for("/data/images/abc.tiff")) == "/data/images/abc_thumb.png"

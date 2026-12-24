import subprocess
from datetime import datetime

import pytest

from clipsy.models import ClipboardEntry, ContentType
from clipsy.storage import StorageManager

# Sentinel to distinguish "not provided" from "explicitly None"
_UNSET = object()

_RealPopen = subprocess.Popen


class _GuardedPopen(_RealPopen):
    def __init__(self, args, *a, **kw):
        cmd = args if isinstance(args, str) else " ".join(map(str, args))
        if cmd.split() and cmd.split()[0].endswith("launchctl"):
            raise AssertionError(f"test tried to run real launchctl: {cmd}")
        super().__init__(args, *a, **kw)


def pytest_configure(config):
    """Run the suite as a background-only process.

    Tests that draw with AppKit (the thumbnail test) otherwise make macOS register
    the test runner as a regular app, which puts a Python icon in the Dock.
    """
    from AppKit import NSApplication, NSApplicationActivationPolicyProhibited

    NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyProhibited)


@pytest.fixture(autouse=True)
def isolate_launchagent(monkeypatch, tmp_path):
    """Keep tests away from the real LaunchAgent.

    A test that reaches the real install path would rewrite
    ~/Library/LaunchAgents/com.clipsy.app.plist and unload/load it, restarting
    the user's running clipsy.
    """
    import clipsy.__main__ as cli

    launchagent_dir = tmp_path / "LaunchAgents"
    monkeypatch.setattr(cli, "LAUNCHAGENT_DIR", launchagent_dir)
    monkeypatch.setattr(cli, "PLIST_PATH", launchagent_dir / cli.PLIST_NAME)
    monkeypatch.setattr(subprocess, "Popen", _GuardedPopen)


@pytest.fixture
def storage():
    mgr = StorageManager(db_path=":memory:")
    yield mgr
    mgr.close()


@pytest.fixture
def make_entry():
    """Factory fixture to create ClipboardEntry instances for testing."""

    def _make_entry(
        text: str = "hello world",
        content_type: ContentType = ContentType.TEXT,
        content_hash: str | None = None,
        pinned: bool = False,
        image_path: str | None = None,
        thumbnail_path: str | None = _UNSET,
        rtf_data: bytes | None = None,
        html_data: bytes | None = None,
    ) -> ClipboardEntry:
        if content_type == ContentType.IMAGE:
            # Use default only if not provided; explicit None stays None
            actual_thumbnail = "/tmp/test_thumb.png" if thumbnail_path is _UNSET else thumbnail_path
            return ClipboardEntry(
                id=None,
                content_type=content_type,
                text_content=None,
                image_path=image_path or "/tmp/test.png",
                preview="[Image: 100x100]",
                content_hash=content_hash or f"hash_{text}",
                byte_size=1000,
                created_at=datetime.now(),
                pinned=pinned,
                thumbnail_path=actual_thumbnail,
            )
        # For TEXT entries, thumbnail_path should be None unless explicitly provided
        text_thumbnail = None if thumbnail_path is _UNSET else thumbnail_path
        return ClipboardEntry(
            id=None,
            content_type=content_type,
            text_content=text,
            image_path=None,
            preview=text[:60] if text else "",
            content_hash=content_hash or f"hash_{text}",
            byte_size=len(text.encode()) if text else 0,
            created_at=datetime.now(),
            pinned=pinned,
            thumbnail_path=text_thumbnail,
            rtf_data=rtf_data,
            html_data=html_data,
        )

    return _make_entry

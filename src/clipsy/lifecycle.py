"""Process lifecycle logging: who started and who stopped Clipsy.

NSApplication.terminate_ ends the process with exit(0) directly, so Python
atexit handlers never run and a quit sent from outside the app (an Apple
Event, logout, another app) would otherwise leave no trace in the log.
A signal (launchd stopping the LaunchAgent, kill) bypasses NSApplication
entirely, so SIGTERM gets its own handler.
"""

import logging
import os
import platform
import signal
import sys

from Foundation import NSObject

from clipsy import __version__

logger = logging.getLogger(__name__)

# Four-char code 'spid': the sender's process id on an incoming Apple Event.
KEY_SENDER_PID_ATTR = int.from_bytes(b"spid", "big")

_observer = None


class _ClipsyTerminationObserver(NSObject):
    def applicationWillTerminate_(self, _notification):
        log_termination()


def stderr_is_file(path) -> bool:
    """True when stderr is redirected to the same file as ``path``.

    The LaunchAgent sends stderr to the log file, so a stderr log handler
    would write every record twice.
    """
    try:
        err = os.fstat(sys.stderr.fileno())
        target = os.stat(path)
    except (OSError, ValueError, AttributeError):
        return False
    return (err.st_dev, err.st_ino) == (target.st_dev, target.st_ino)


def log_startup() -> None:
    logger.info(
        "Clipsy %s starting (pid %d, Python %s)",
        __version__,
        os.getpid(),
        platform.python_version(),
    )


def describe_quit_sender() -> str:
    """Describe who asked the app to quit, from the current Apple Event if any."""
    try:
        from AppKit import NSRunningApplication
        from Foundation import NSAppleEventManager

        event = NSAppleEventManager.sharedAppleEventManager().currentAppleEvent()
        if event is None:
            return "no Apple Event (menu Quit, or session end)"
        descriptor = event.attributeDescriptorForKeyword_(KEY_SENDER_PID_ATTR)
        if descriptor is None:
            return "Apple Event without sender pid"
        pid = descriptor.int32Value()
        app = NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
        name = app.localizedName() if app is not None else None
        return f"Apple Event from pid {pid} ({name or 'unknown'})"
    except Exception:
        logger.exception("Could not identify quit sender")
        return "unknown"


def _flush_log_handlers() -> None:
    for handler in logging.getLogger().handlers:
        handler.flush()


def log_termination() -> None:
    logger.info("Clipsy terminating (pid %d): %s", os.getpid(), describe_quit_sender())
    _flush_log_handlers()


def _on_terminating_signal(signum, _frame) -> None:
    """Log the signal, then die from it exactly as without this handler."""
    logger.info("Clipsy terminating (pid %d): signal %s", os.getpid(), signal.Signals(signum).name)
    _flush_log_handlers()
    signal.signal(signum, signal.SIG_DFL)
    os.kill(os.getpid(), signum)


def install_signal_logger() -> None:
    """Log a line when launchd or kill stops Clipsy with SIGTERM."""
    signal.signal(signal.SIGTERM, _on_terminating_signal)


def make_menu_bar_only() -> bool:
    """Run as a menu bar app: no Dock icon, no app switcher entry. Returns True if set.

    Clipsy runs under Python.app, which macOS treats as a regular app with a Dock
    icon unless told otherwise. After a quit, that icon can linger while system
    helpers the app started are still alive.
    """
    try:
        from AppKit import NSApplication, NSApplicationActivationPolicyAccessory

        return bool(NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyAccessory))
    except Exception:
        logger.exception("Could not hide the Dock icon")
        return False


def install_termination_logger() -> bool:
    """Log a line when NSApplication is about to terminate. Returns True if installed."""
    global _observer
    if _observer is not None:
        return True
    try:
        from AppKit import NSApplicationWillTerminateNotification
        from Foundation import NSNotificationCenter

        observer = _ClipsyTerminationObserver.alloc().init()
        NSNotificationCenter.defaultCenter().addObserver_selector_name_object_(
            observer, "applicationWillTerminate:", NSApplicationWillTerminateNotification, None
        )
        _observer = observer
        return True
    except Exception:
        logger.exception("Could not install termination logger")
        return False

import logging
import sys
from unittest.mock import MagicMock, patch

import pytest

from clipsy import lifecycle


@pytest.fixture(autouse=True)
def reset_observer():
    lifecycle._observer = None
    yield
    lifecycle._observer = None


class TestStderrIsFile:
    def test_true_when_stderr_points_at_the_file(self, tmp_path):
        log = tmp_path / "clipsy.log"
        with open(log, "w") as f:
            with patch.object(sys, "stderr", f):
                assert lifecycle.stderr_is_file(log) is True

    def test_false_when_stderr_is_another_file(self, tmp_path):
        log = tmp_path / "clipsy.log"
        log.write_text("")
        with open(tmp_path / "other.log", "w") as f:
            with patch.object(sys, "stderr", f):
                assert lifecycle.stderr_is_file(log) is False

    def test_false_when_log_file_missing(self, tmp_path):
        with open(tmp_path / "other.log", "w") as f:
            with patch.object(sys, "stderr", f):
                assert lifecycle.stderr_is_file(tmp_path / "missing.log") is False

    def test_false_when_stderr_has_no_fileno(self, tmp_path):
        log = tmp_path / "clipsy.log"
        log.write_text("")
        with patch.object(sys, "stderr", object()):
            assert lifecycle.stderr_is_file(log) is False


class TestLogStartup:
    def test_logs_version_pid_and_python(self, caplog):
        with caplog.at_level(logging.INFO, logger="clipsy.lifecycle"):
            lifecycle.log_startup()

        message = caplog.records[-1].getMessage()
        assert "starting" in message
        assert lifecycle.__version__ in message
        assert "pid" in message


class TestDescribeQuitSender:
    def _manager_returning(self, event):
        manager = MagicMock()
        manager.sharedAppleEventManager.return_value.currentAppleEvent.return_value = event
        return manager

    def test_no_apple_event(self):
        with patch("Foundation.NSAppleEventManager", self._manager_returning(None)):
            assert lifecycle.describe_quit_sender().startswith("no Apple Event")

    def test_apple_event_without_sender_pid(self):
        event = MagicMock()
        event.attributeDescriptorForKeyword_.return_value = None
        with patch("Foundation.NSAppleEventManager", self._manager_returning(event)):
            assert lifecycle.describe_quit_sender() == "Apple Event without sender pid"

    def test_apple_event_names_sender_app(self):
        event = MagicMock()
        event.attributeDescriptorForKeyword_.return_value.int32Value.return_value = 4321
        running = MagicMock()
        running.runningApplicationWithProcessIdentifier_.return_value.localizedName.return_value = "Script Editor"
        with patch("Foundation.NSAppleEventManager", self._manager_returning(event)), patch(
            "AppKit.NSRunningApplication", running
        ):
            assert lifecycle.describe_quit_sender() == "Apple Event from pid 4321 (Script Editor)"

        event.attributeDescriptorForKeyword_.assert_called_once_with(lifecycle.KEY_SENDER_PID_ATTR)
        running.runningApplicationWithProcessIdentifier_.assert_called_once_with(4321)

    def test_apple_event_sender_no_longer_running(self):
        event = MagicMock()
        event.attributeDescriptorForKeyword_.return_value.int32Value.return_value = 4321
        running = MagicMock()
        running.runningApplicationWithProcessIdentifier_.return_value = None
        with patch("Foundation.NSAppleEventManager", self._manager_returning(event)), patch(
            "AppKit.NSRunningApplication", running
        ):
            assert lifecycle.describe_quit_sender() == "Apple Event from pid 4321 (unknown)"

    def test_error_returns_unknown(self):
        manager = MagicMock()
        manager.sharedAppleEventManager.side_effect = RuntimeError("boom")
        with patch("Foundation.NSAppleEventManager", manager):
            assert lifecycle.describe_quit_sender() == "unknown"

    def test_sender_pid_attr_is_spid(self):
        assert lifecycle.KEY_SENDER_PID_ATTR == 0x73706964


class TestLogTermination:
    def test_logs_sender_and_flushes_handlers(self, caplog):
        handler = MagicMock()
        handler.level = logging.NOTSET
        root = logging.getLogger()
        root.addHandler(handler)
        try:
            with patch.object(lifecycle, "describe_quit_sender", return_value="no Apple Event"), caplog.at_level(
                logging.INFO, logger="clipsy.lifecycle"
            ):
                lifecycle.log_termination()
        finally:
            root.removeHandler(handler)

        message = caplog.records[-1].getMessage()
        assert "terminating" in message
        assert "no Apple Event" in message
        handler.flush.assert_called()


class TestSignalLogger:
    def test_install_handles_sigterm(self):
        import signal

        with patch.object(lifecycle.signal, "signal") as mock_signal:
            lifecycle.install_signal_logger()
        mock_signal.assert_called_once_with(signal.SIGTERM, lifecycle._on_terminating_signal)

    def test_sigterm_is_logged_flushed_then_redelivered(self, caplog):
        import signal

        order = []
        handler = MagicMock()
        handler.level = logging.NOTSET
        handler.flush.side_effect = lambda: order.append("flush")
        root = logging.getLogger()
        root.addHandler(handler)
        try:
            with patch.object(lifecycle.signal, "signal", side_effect=lambda *a: order.append(("signal", *a))), patch.object(
                lifecycle.os, "kill", side_effect=lambda *a: order.append(("kill", *a))
            ), caplog.at_level(logging.INFO, logger="clipsy.lifecycle"):
                lifecycle._on_terminating_signal(signal.SIGTERM, None)
        finally:
            root.removeHandler(handler)

        message = caplog.records[-1].getMessage()
        assert message.startswith("Clipsy terminating (pid ")
        assert message.endswith("): signal SIGTERM")
        pid = lifecycle.os.getpid()
        assert order == ["flush", ("signal", signal.SIGTERM, signal.SIG_DFL), ("kill", pid, signal.SIGTERM)]


class TestMakeMenuBarOnly:
    def test_sets_accessory_activation_policy(self):
        from AppKit import NSApplicationActivationPolicyAccessory

        with patch("AppKit.NSApplication") as ns_app:
            ns_app.sharedApplication.return_value.setActivationPolicy_.return_value = True
            assert lifecycle.make_menu_bar_only() is True

        ns_app.sharedApplication.return_value.setActivationPolicy_.assert_called_once_with(
            NSApplicationActivationPolicyAccessory
        )

    def test_refused_policy_returns_false(self):
        with patch("AppKit.NSApplication") as ns_app:
            ns_app.sharedApplication.return_value.setActivationPolicy_.return_value = False
            assert lifecycle.make_menu_bar_only() is False

    def test_failure_is_logged_not_raised(self, caplog):
        with patch("AppKit.NSApplication") as ns_app, caplog.at_level(logging.ERROR, logger="clipsy.lifecycle"):
            ns_app.sharedApplication.side_effect = RuntimeError("boom")
            assert lifecycle.make_menu_bar_only() is False
        assert "Could not hide the Dock icon" in caplog.text


class TestInstallTerminationLogger:
    def test_registers_observer_for_will_terminate(self):
        center = MagicMock()
        with patch("Foundation.NSNotificationCenter") as nc:
            nc.defaultCenter.return_value = center
            assert lifecycle.install_termination_logger() is True

        from AppKit import NSApplicationWillTerminateNotification

        args = center.addObserver_selector_name_object_.call_args[0]
        assert args[1] == "applicationWillTerminate:"
        assert args[2] == NSApplicationWillTerminateNotification
        assert args[3] is None
        assert lifecycle._observer is args[0]

    def test_observer_callback_logs_termination(self):
        with patch("Foundation.NSNotificationCenter"):
            lifecycle.install_termination_logger()

        with patch.object(lifecycle, "log_termination") as log_termination:
            lifecycle._observer.applicationWillTerminate_(None)

        log_termination.assert_called_once()

    def test_second_call_does_not_register_again(self):
        with patch("Foundation.NSNotificationCenter") as nc:
            lifecycle.install_termination_logger()
            lifecycle.install_termination_logger()

        assert nc.defaultCenter.return_value.addObserver_selector_name_object_.call_count == 1

    def test_failure_returns_false(self):
        with patch("Foundation.NSNotificationCenter") as nc:
            nc.defaultCenter.side_effect = RuntimeError("boom")
            assert lifecycle.install_termination_logger() is False
        assert lifecycle._observer is None

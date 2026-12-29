"""Tests for __main__.py CLI and LaunchAgent functions."""

import plistlib
import sys
from unittest.mock import MagicMock, patch

import pytest

from clipsy.__main__ import (
    check_status,
    create_plist,
    get_clipsy_command,
    install_launchagent,
    main,
    uninstall_launchagent,
)


class TestCreatePlist:
    def test_contains_label(self):
        plist = create_plist(["/usr/local/bin/clipsy"])
        assert "<string>com.clipsy.app</string>" in plist

    def test_contains_clipsy_path(self):
        plist = create_plist(["/opt/homebrew/bin/clipsy"])
        assert "<string>/opt/homebrew/bin/clipsy</string>" in plist

    def test_contains_run_argument(self):
        plist = create_plist(["/usr/local/bin/clipsy"])
        assert "<string>run</string>" in plist

    def test_contains_keep_alive(self):
        plist = create_plist(["/usr/local/bin/clipsy"])
        assert "<key>KeepAlive</key>" in plist
        assert "<true/>" in plist

    def test_contains_log_path(self):
        plist = create_plist(["/usr/local/bin/clipsy"])
        assert "clipsy.log</string>" in plist

    def test_valid_xml(self):
        plist = create_plist(["/usr/local/bin/clipsy"])
        assert plist.startswith("<?xml version=")
        assert "</plist>" in plist

    def test_no_settings_means_no_environment(self):
        plist = plistlib.loads(create_plist(["/usr/local/bin/clipsy"]).encode())
        assert "EnvironmentVariables" not in plist

    def test_settings_become_environment_variables(self):
        settings = {"CLIPSY_AUTO_PASTE": "false", "CLIPSY_MENU_DISPLAY_COUNT": "20"}
        plist = plistlib.loads(create_plist(["/usr/local/bin/clipsy"], settings).encode())
        assert plist["EnvironmentVariables"] == settings
        assert plist["ProgramArguments"] == ["/usr/local/bin/clipsy", "run"]

    def test_module_command_becomes_separate_arguments(self):
        plist = plistlib.loads(create_plist(["/venv/bin/python", "-m", "clipsy"]).encode())
        assert plist["ProgramArguments"] == ["/venv/bin/python", "-m", "clipsy", "run"]

    def test_setting_values_are_escaped(self):
        plist = plistlib.loads(create_plist(["/usr/local/bin/clipsy"], {"CLIPSY_AUTO_PASTE": "a<&b"}).encode())
        assert plist["EnvironmentVariables"] == {"CLIPSY_AUTO_PASTE": "a<&b"}


class TestGetClipsyCommand:
    def test_uses_the_running_clipsy_script(self, tmp_path, monkeypatch):
        script = tmp_path / "bin" / "clipsy"
        script.parent.mkdir()
        script.write_text("#!/usr/bin/env python3\n")
        monkeypatch.setattr("sys.argv", [str(script)])
        assert get_clipsy_command() == [str(script)]

    def test_relative_script_path_becomes_absolute(self, tmp_path, monkeypatch):
        (tmp_path / ".venv" / "bin").mkdir(parents=True)
        (tmp_path / ".venv" / "bin" / "clipsy").write_text("#!/usr/bin/env python3\n")
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("sys.argv", [".venv/bin/clipsy"])
        assert get_clipsy_command() == [str(tmp_path / ".venv" / "bin" / "clipsy")]

    def test_symlinked_script_is_not_resolved(self, tmp_path, monkeypatch):
        target = tmp_path / "Cellar" / "clipsy" / "1.0" / "bin" / "clipsy"
        target.parent.mkdir(parents=True)
        target.write_text("#!/usr/bin/env python3\n")
        link = tmp_path / "bin" / "clipsy"
        link.parent.mkdir()
        link.symlink_to(target)
        monkeypatch.setattr("sys.argv", [str(link)])
        assert get_clipsy_command() == [str(link)]

    def test_module_run_uses_this_python(self, monkeypatch):
        monkeypatch.setattr("sys.argv", ["/somewhere/clipsy/__main__.py"])
        assert get_clipsy_command() == [sys.executable, "-m", "clipsy"]

    def test_ignores_path_lookup(self, monkeypatch):
        monkeypatch.setattr("sys.argv", ["/somewhere/clipsy/__main__.py"])
        with patch("shutil.which", return_value="/other/bin/clipsy"):
            assert get_clipsy_command() == [sys.executable, "-m", "clipsy"]


class TestInstallLaunchAgent:
    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    @patch("clipsy.__main__.LAUNCHAGENT_DIR")
    @patch("clipsy.__main__.ensure_dirs")
    @patch("clipsy.__main__.get_clipsy_command", return_value=["/usr/local/bin/clipsy"])
    def test_install_success(self, _mock_path, _mock_dirs, mock_la_dir, mock_plist, mock_run):
        mock_plist.exists.return_value = False
        mock_run.return_value = MagicMock(returncode=0)
        assert install_launchagent() == 0

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    @patch("clipsy.__main__.LAUNCHAGENT_DIR")
    @patch("clipsy.__main__.ensure_dirs")
    @patch("clipsy.__main__.get_clipsy_command", return_value=["/usr/local/bin/clipsy"])
    def test_install_failure(self, _mock_path, _mock_dirs, mock_la_dir, mock_plist, mock_run):
        mock_plist.exists.return_value = False
        mock_run.return_value = MagicMock(returncode=1, stderr="load failed")
        assert install_launchagent() == 1

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    @patch("clipsy.__main__.LAUNCHAGENT_DIR")
    @patch("clipsy.__main__.ensure_dirs")
    @patch("clipsy.__main__.get_clipsy_command", return_value=["/usr/local/bin/clipsy"])
    def test_install_unloads_existing(self, _mock_path, _mock_dirs, mock_la_dir, mock_plist, mock_run):
        mock_plist.exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0)
        install_launchagent()
        # First call should be unload, second should be load
        assert mock_run.call_count == 2

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    @patch("clipsy.__main__.LAUNCHAGENT_DIR")
    @patch("clipsy.__main__.ensure_dirs")
    @patch("clipsy.__main__.get_clipsy_command", return_value=["/usr/local/bin/clipsy"])
    def test_install_passes_shell_settings(self, _mock_path, _mock_dirs, mock_la_dir, mock_plist, mock_run, monkeypatch, capsys):
        mock_plist.exists.return_value = False
        mock_run.return_value = MagicMock(returncode=0)
        monkeypatch.setenv("CLIPSY_AUTO_PASTE", "false")
        monkeypatch.delenv("CLIPSY_MENU_DISPLAY_COUNT", raising=False)
        monkeypatch.setenv("CLIPSY_DATA_DIR", "/tmp/elsewhere")

        install_launchagent()

        plist = plistlib.loads(mock_plist.write_text.call_args.args[0].encode())
        assert plist["EnvironmentVariables"] == {"CLIPSY_AUTO_PASTE": "false"}
        assert "Settings passed to the service: CLIPSY_AUTO_PASTE=false" in capsys.readouterr().out

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    @patch("clipsy.__main__.LAUNCHAGENT_DIR")
    @patch("clipsy.__main__.ensure_dirs")
    @patch("clipsy.__main__.get_clipsy_command", return_value=["/usr/local/bin/clipsy"])
    def test_install_without_settings_writes_none(self, _mock_path, _mock_dirs, mock_la_dir, mock_plist, mock_run, monkeypatch, capsys):
        mock_plist.exists.return_value = False
        mock_run.return_value = MagicMock(returncode=0)
        monkeypatch.delenv("CLIPSY_AUTO_PASTE", raising=False)
        monkeypatch.delenv("CLIPSY_MENU_DISPLAY_COUNT", raising=False)

        install_launchagent()

        plist = plistlib.loads(mock_plist.write_text.call_args.args[0].encode())
        assert "EnvironmentVariables" not in plist
        assert "Settings passed" not in capsys.readouterr().out


class TestUninstallLaunchAgent:
    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    def test_uninstall_not_installed(self, mock_plist, _mock_run):
        mock_plist.exists.return_value = False
        assert uninstall_launchagent() == 0

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    def test_uninstall_success(self, mock_plist, mock_run):
        mock_plist.exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0)
        assert uninstall_launchagent() == 0
        mock_plist.unlink.assert_called_once()


# Shape of `launchctl list com.clipsy.app` for a running job (macOS 27, 2026-12-29)
LAUNCHCTL_RUNNING = """{
\t"LimitLoadToSessionType" = "Aqua";
\t"Label" = "com.clipsy.app";
\t"OnDemand" = false;
\t"LastExitStatus" = 0;
\t"PID" = 4342;
\t"Program" = "/Users/example/.local/bin/clipsy";
};
"""


class TestCheckStatus:
    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    def test_running(self, mock_plist, mock_run, capsys):
        mock_plist.exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0, stdout=LAUNCHCTL_RUNNING)
        assert check_status() == 0
        assert "Clipsy is running (pid 4342)." in capsys.readouterr().out

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    def test_loaded_but_not_running(self, mock_plist, mock_run, capsys):
        mock_plist.exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0, stdout=LAUNCHCTL_RUNNING.replace('\t"PID" = 4342;\n', "").replace('"LastExitStatus" = 0;', '"LastExitStatus" = 256;'))
        assert check_status() == 1
        out = capsys.readouterr().out
        assert "Clipsy is loaded but not running (last exit status 256)." in out
        assert "clipsy.log" in out

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    def test_loaded_without_exit_status(self, mock_plist, mock_run, capsys):
        mock_plist.exists.return_value = True
        mock_run.return_value = MagicMock(returncode=0, stdout='{\n\t"Label" = "com.clipsy.app";\n};\n')
        assert check_status() == 1
        assert "Clipsy is loaded but not running." in capsys.readouterr().out

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    def test_not_running_installed(self, mock_plist, mock_run):
        mock_plist.exists.return_value = True
        mock_run.return_value = MagicMock(returncode=1)
        assert check_status() == 1

    @patch("clipsy.__main__.subprocess.run")
    @patch("clipsy.__main__.PLIST_PATH")
    def test_not_running_not_installed(self, mock_plist, mock_run, capsys):
        mock_plist.exists.return_value = False
        mock_run.return_value = MagicMock(returncode=1)
        assert check_status() == 1
        # Installing is the bare command; "clipsy install" is rejected by the argument parser
        assert capsys.readouterr().out.endswith("LaunchAgent not installed. Run: clipsy\n")


class TestCLIParsing:
    @patch("clipsy.__main__.install_launchagent", return_value=0)
    def test_default_installs(self, mock_install):
        with patch("sys.argv", ["clipsy"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0
            mock_install.assert_called_once()

    @patch("clipsy.__main__.uninstall_launchagent", return_value=0)
    def test_uninstall_command(self, mock_uninstall):
        with patch("sys.argv", ["clipsy", "uninstall"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0
            mock_uninstall.assert_called_once()

    @patch("clipsy.__main__.check_status", return_value=0)
    def test_status_command(self, mock_status):
        with patch("sys.argv", ["clipsy", "status"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0
            mock_status.assert_called_once()

    @patch("clipsy.__main__.run_app")
    def test_run_command(self, mock_run):
        with patch("sys.argv", ["clipsy", "run"]):
            main()
            mock_run.assert_called_once()


class TestRunApp:
    @patch("clipsy.__main__.lifecycle")
    @patch("clipsy.app.ClipsyApp")
    @patch("clipsy.__main__.logging.StreamHandler")
    @patch("clipsy.__main__.logging.FileHandler")
    @patch("clipsy.__main__.logging.basicConfig")
    @patch("clipsy.__main__.ensure_dirs")
    def test_run_app_initializes_and_runs(
        self, mock_dirs, mock_logging, mock_file_handler, mock_stream_handler, mock_app_class, mock_lifecycle
    ):
        from clipsy.__main__ import run_app

        mock_app = MagicMock()
        mock_app_class.return_value = mock_app

        run_app()

        mock_dirs.assert_called_once()
        mock_logging.assert_called_once()
        mock_app_class.assert_called_once()
        mock_app.run.assert_called_once()

    @patch("clipsy.__main__.lifecycle")
    @patch("clipsy.app.ClipsyApp")
    @patch("clipsy.__main__.logging.StreamHandler")
    @patch("clipsy.__main__.logging.FileHandler")
    @patch("clipsy.__main__.logging.basicConfig")
    @patch("clipsy.__main__.ensure_dirs")
    def test_run_app_configures_logging(
        self, mock_dirs, mock_logging, mock_file_handler, mock_stream_handler, mock_app_class, mock_lifecycle
    ):
        from clipsy.__main__ import run_app

        mock_app_class.return_value = MagicMock()
        mock_lifecycle.stderr_is_file.return_value = False

        run_app()

        call_kwargs = mock_logging.call_args[1]
        assert call_kwargs["level"] == 20  # logging.INFO
        assert "%(asctime)s" in call_kwargs["format"]
        assert len(call_kwargs["handlers"]) == 2

    @patch("clipsy.__main__.lifecycle")
    @patch("clipsy.app.ClipsyApp")
    @patch("clipsy.__main__.logging.StreamHandler")
    @patch("clipsy.__main__.logging.FileHandler")
    @patch("clipsy.__main__.logging.basicConfig")
    @patch("clipsy.__main__.ensure_dirs")
    def test_run_app_skips_stderr_handler_when_stderr_is_log_file(
        self, mock_dirs, mock_logging, mock_file_handler, mock_stream_handler, mock_app_class, mock_lifecycle
    ):
        from clipsy.__main__ import run_app

        mock_app_class.return_value = MagicMock()
        mock_lifecycle.stderr_is_file.return_value = True

        run_app()

        handlers = mock_logging.call_args[1]["handlers"]
        assert handlers == [mock_file_handler.return_value]
        mock_stream_handler.assert_not_called()

    @patch("clipsy.__main__.lifecycle")
    @patch("clipsy.app.ClipsyApp")
    @patch("clipsy.__main__.logging.StreamHandler")
    @patch("clipsy.__main__.logging.FileHandler")
    @patch("clipsy.__main__.logging.basicConfig")
    @patch("clipsy.__main__.ensure_dirs")
    def test_run_app_logs_startup_and_installs_termination_loggers_before_run(
        self, mock_dirs, mock_logging, mock_file_handler, mock_stream_handler, mock_app_class, mock_lifecycle
    ):
        from clipsy.__main__ import run_app

        calls = []
        mock_lifecycle.log_startup.side_effect = lambda: calls.append("startup")
        mock_lifecycle.make_menu_bar_only.side_effect = lambda: calls.append("menu-bar-only")
        mock_lifecycle.install_termination_logger.side_effect = lambda: calls.append("observer")
        mock_lifecycle.install_signal_logger.side_effect = lambda: calls.append("signal")
        mock_app = MagicMock()
        mock_app.run.side_effect = lambda: calls.append("run")
        mock_app_class.return_value = mock_app

        run_app()

        assert calls == ["startup", "menu-bar-only", "observer", "signal", "run"]


class TestModuleEntryPoint:
    def test_module_entry_point(self, capsys):
        import importlib.util
        import sys
        from pathlib import Path

        main_file = Path(__file__).parent.parent / "src" / "clipsy" / "__main__.py"

        spec = importlib.util.spec_from_file_location("__main__", main_file)
        module = importlib.util.module_from_spec(spec)

        # --help exits inside argparse, so running the module as __main__ has no side
        # effects; any patch set on `module` before exec_module would be overwritten.
        with patch("sys.argv", ["clipsy", "--help"]):
            old_modules = sys.modules.copy()
            try:
                sys.modules["__main__"] = module
                with pytest.raises(SystemExit) as exc:
                    spec.loader.exec_module(module)
            finally:
                sys.modules.clear()
                sys.modules.update(old_modules)

        assert exc.value.code == 0
        assert "Clipboard history manager for macOS" in capsys.readouterr().out


class TestLaunchAgentGuard:
    def test_real_launchctl_is_blocked(self):
        import subprocess

        with pytest.raises(AssertionError, match="real launchctl"):
            subprocess.run(["launchctl", "list"])

    def test_other_commands_still_run(self):
        import subprocess

        assert subprocess.run(["true"]).returncode == 0

    def test_launchagent_paths_point_at_tmp(self, tmp_path):
        import clipsy.__main__ as cli

        assert cli.PLIST_PATH.is_relative_to(tmp_path)
        assert cli.LAUNCHAGENT_DIR.is_relative_to(tmp_path)

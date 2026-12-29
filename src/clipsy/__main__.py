import argparse
import logging
import os
import re
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from clipsy import lifecycle
from clipsy.config import LOG_PATH, SERVICE_SETTINGS
from clipsy.utils import ensure_dirs

PLIST_NAME = "com.clipsy.app.plist"
LAUNCHAGENT_DIR = Path.home() / "Library" / "LaunchAgents"
PLIST_PATH = LAUNCHAGENT_DIR / PLIST_NAME


def get_clipsy_command() -> list[str]:
    """The command that starts this same clipsy, independent of the shell's PATH.

    The path is kept as given, not resolved: Homebrew's bin/clipsy is a symlink into a
    versioned Cellar folder that the next upgrade removes.
    """
    script = Path(sys.argv[0])
    if script.name == "clipsy" and script.is_file():
        return [str(script.absolute())]
    return [sys.executable, "-m", "clipsy"]


def create_plist(command: list[str], settings: dict[str, str] | None = None) -> str:
    """Generate the LaunchAgent plist content, passing the given settings to the service as environment variables."""
    data_dir = Path.home() / ".local" / "share" / "clipsy"
    program = "".join(f"\n        <string>{escape(arg)}</string>" for arg in command)
    environment = ""
    if settings:
        pairs = "".join(
            f"\n        <key>{escape(name)}</key>\n        <string>{escape(value)}</string>" for name, value in settings.items()
        )
        environment = f"\n    <key>EnvironmentVariables</key>\n    <dict>{pairs}\n    </dict>"
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.clipsy.app</string>
    <key>ProgramArguments</key>
    <array>{program}
        <string>run</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{data_dir}/clipsy.log</string>
    <key>StandardErrorPath</key>
    <string>{data_dir}/clipsy.log</string>{environment}
</dict>
</plist>
"""


def install_launchagent() -> int:
    """Install and start the LaunchAgent."""
    ensure_dirs()

    command = get_clipsy_command()
    print(f"Installing LaunchAgent for: {' '.join(command)}")

    # Create LaunchAgents directory if needed
    LAUNCHAGENT_DIR.mkdir(parents=True, exist_ok=True)

    # Unload existing if present
    if PLIST_PATH.exists():
        subprocess.run(
            ["launchctl", "unload", str(PLIST_PATH)],
            capture_output=True,
        )

    settings = {name: os.environ[name] for name in SERVICE_SETTINGS if name in os.environ}
    PLIST_PATH.write_text(create_plist(command, settings))
    print(f"Created: {PLIST_PATH}")
    if settings:
        print("Settings passed to the service: " + ", ".join(f"{name}={value}" for name, value in settings.items()))

    # Load the agent
    result = subprocess.run(
        ["launchctl", "load", str(PLIST_PATH)],
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        print("Clipsy is now running in the background.")
        print("It will start automatically on login.")
        return 0
    else:
        print(f"Failed to load LaunchAgent: {result.stderr}")
        return 1


def uninstall_launchagent() -> int:
    """Stop and remove the LaunchAgent."""
    if not PLIST_PATH.exists():
        print("LaunchAgent not installed.")
        return 0

    # Unload
    subprocess.run(
        ["launchctl", "unload", str(PLIST_PATH)],
        capture_output=True,
    )

    # Remove plist
    PLIST_PATH.unlink()
    print("LaunchAgent uninstalled.")
    print("Clipsy will no longer start on login.")
    return 0


def check_status() -> int:
    """Check if Clipsy is running."""
    result = subprocess.run(
        ["launchctl", "list", "com.clipsy.app"],
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        # launchctl answers for any loaded job; only a running one has a "PID" line
        pid = re.search(r'"PID" = (\d+);', result.stdout)
        if pid:
            print(f"Clipsy is running (pid {pid.group(1)}).")
            if PLIST_PATH.exists():
                print(f"LaunchAgent: {PLIST_PATH}")
            return 0
        last_exit = re.search(r'"LastExitStatus" = (-?\d+);', result.stdout)
        print("Clipsy is loaded but not running" + (f" (last exit status {last_exit.group(1)})." if last_exit else "."))
        print(f"See the log: {LOG_PATH}")
        return 1
    else:
        print("Clipsy is not running.")
        if PLIST_PATH.exists():
            print(f"LaunchAgent installed but not loaded: {PLIST_PATH}")
        else:
            print("LaunchAgent not installed. Run: clipsy")
        return 1


def run_app():
    """Run the Clipsy application."""
    ensure_dirs()

    handlers = [logging.FileHandler(LOG_PATH)]
    if not lifecycle.stderr_is_file(LOG_PATH):
        handlers.append(logging.StreamHandler(sys.stderr))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )
    lifecycle.log_startup()

    from clipsy.app import ClipsyApp

    app = ClipsyApp()
    lifecycle.make_menu_bar_only()
    lifecycle.install_termination_logger()
    lifecycle.install_signal_logger()
    app.run()


def main():
    parser = argparse.ArgumentParser(
        description="Clipsy - Clipboard history manager for macOS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  (none)      Install and run as background service (default)
  uninstall   Remove LaunchAgent
  status      Check if Clipsy is running
  run         Run in foreground (for debugging)

Examples:
  clipsy            # Install and start as background service
  clipsy status     # Check if running
  clipsy uninstall  # Stop and remove from login items
  clipsy run        # Run in foreground (debugging)
""",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=["uninstall", "status", "run"],
        help="Command to run",
    )

    args = parser.parse_args()

    if args.command == "uninstall":
        sys.exit(uninstall_launchagent())
    elif args.command == "status":
        sys.exit(check_status())
    elif args.command == "run":
        run_app()
    else:
        # Default: install and start as background service
        sys.exit(install_launchagent())


if __name__ == "__main__":
    main()

# Clipsy

[![PyPI](https://img.shields.io/pypi/v/clipsy)](https://pypi.org/project/clipsy/)
[![CI](https://github.com/brencon/clipsy/actions/workflows/ci.yml/badge.svg)](https://github.com/brencon/clipsy/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/brencon/clipsy/branch/main/graph/badge.svg)](https://codecov.io/gh/brencon/clipsy)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Platform: macOS](https://img.shields.io/badge/platform-macOS-lightgrey.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A lightweight clipboard history manager for macOS. Runs as a menu bar icon: no admin privileges, no code signing, no App Store required.

## Features

- **Clipboard history**: Automatically captures text, images, and file copies; a copied file that is still on disk goes back as a file, so Finder pastes the file itself
- **Image thumbnails**: Visual previews for copied images in the menu
- **Sensitive data masking**: Auto-detects API keys, passwords, SSNs, credit cards, private keys, and tokens; displays masked previews with 🔒 icon. Card numbers must pass the card checksum, so order and tracking numbers are not masked
- **Search**: Full-text search across all clipboard entries (SQLite FTS5)
- **Rich text preservation**: Preserves RTF and HTML formatting when re-copying from history (e.g., bold, italic, links from web pages)
- **Pin favorites**: Option-click to pin up to 5 frequently-used snippets (sensitive data cannot be pinned); Clear History keeps them
- **Auto-paste**: Click any entry and it pastes directly where your cursor was (toggle on/off from the menu; requires macOS Accessibility permission)
- **Deduplication**: Copying the same content twice bumps it to the top instead of creating a duplicate
- **Auto-purge**: Keeps the most recent 500 entries, automatically cleans up old ones
- **Persistent storage**: History survives app restarts (SQLite database)
- **Corporate IT friendly**: Runs as a plain Python process, no `.app` bundle or Gatekeeper issues
- **Quiet confirmations**: Pinning, unpinning and copy-only clicks show a short message next to the menu bar icon (for example `✂️ Pinned`); a click that auto-pastes shows nothing. No notification permission needed

## Requirements

- macOS
- Python 3.10+ (tested on 3.10 to 3.14; Homebrew recommended: `brew install python3`)

## Installation

### Via Homebrew (recommended)

```bash
brew install brencon/clipsy/clipsy
clipsy
```

### Via pipx

```bash
brew install pipx
pipx install clipsy
clipsy
```

### Via pip

```bash
pip install clipsy
clipsy
```

### From source

```bash
git clone https://github.com/brencon/clipsy.git
cd clipsy
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/clipsy
```

### Upgrading

```bash
brew update && brew upgrade clipsy   # Homebrew
pipx upgrade clipsy                  # pipx
```

An upgrade replaces Clipsy's files but does not stop the copy that is already running. Choose **Quit** from the Clipsy menu afterwards: the login item starts the new version within a few seconds. Your history and settings carry over. So does Accessibility permission, unless the upgrade also updated Python (`brew upgrade` can update `python@3.x` with Clipsy); then re-grant it as described under [Auto-Paste](#auto-paste).

## Usage

After running `clipsy`, the app installs as a background service and starts automatically on login. A scissors icon (✂️) appears in your menu bar.

Then just use your Mac normally. Every time you copy something, it shows up in the Clipsy menu:

```
[✂️ Icon]
├── Clipsy - Clipboard History
├── ──────────────────
├── Search...
├── ──────────────────
├── 📌 Pinned ►
│   ├── "my-api-endpoint.com/v1..."
│   ├── "SELECT * FROM users..."
│   ├── ──────────────────
│   └── Clear Pinned
├── ──────────────────
├── "Meeting notes for Q3 plan..."
├── "https://github.com/example..."
├── 🔒 "password=••••••••"
├── [thumbnail] "[Image: 1920x1080]"
├── ... (up to 10 items, configurable)
├── ──────────────────
├── Auto-Paste: On
├── ──────────────────
├── Clear History
├── ──────────────────
├── Support Clipsy
├── ──────────────────
└── Quit Clipsy
```

**Tip:** Hold **Option (⌥)** while clicking an entry to pin/unpin it.

## Commands

```bash
clipsy            # Install and start as background service (default)
clipsy status     # Check if running
clipsy uninstall  # Remove from login items
clipsy run        # Run in foreground (for debugging)
```

## Configuration

| Variable | Default | Range | Description |
|----------|---------|-------|-------------|
| `CLIPSY_MENU_DISPLAY_COUNT` | `10` | 5 to 50 | Number of entries shown in the menu |
| `CLIPSY_AUTO_PASTE` | `true` | `true`/`false` | Auto-paste on click (requires Accessibility permission); the Auto-Paste menu item overrides it once used |

Set them in your shell, then run `clipsy` to apply them: it copies these settings into the login item and restarts it.

```bash
# Example: show 20 entries in the menu
export CLIPSY_MENU_DISPLAY_COUNT=20

# Disable auto-paste (click copies to clipboard only)
export CLIPSY_AUTO_PASTE=false

clipsy
```

Running `clipsy` again from a shell without them goes back to the defaults. Upgrades keep them. The **Auto-Paste** menu item switches auto-paste and Clipsy remembers the choice across restarts and upgrades. Once you have used the menu item, it takes precedence: `CLIPSY_AUTO_PASTE` only sets auto-paste until then.

### Auto-Paste

When Auto-Paste is enabled (the default), clicking a Clipsy entry copies it to the clipboard **and** pastes it directly where your cursor was, so there is no need to press Cmd+V. You can toggle this on/off from the menu.

Auto-Paste requires **macOS Accessibility permission** for the process running Clipsy. Grant it in **System Settings > Privacy & Security > Accessibility**:

- Started at login (the default install): the **Python** app that runs Clipsy (for a Homebrew Python, `Python.app` inside the `python@3.x` framework).
- Started with `clipsy run` from a terminal: that terminal app (Terminal, iTerm, VS Code).

Without the permission, Clipsy copies only: the menu shows `Auto-Paste: On (needs Accessibility permission)`, a click shows `✂️ Copied only` next to the menu bar icon for a moment, and the log records it at startup.

Homebrew Python is not signed by a developer, so macOS ties the permission to that exact Python build. After a Python upgrade, re-grant it (remove and re-add Python in the Accessibility list). On a managed Mac, changing Accessibility settings may need an administrator session.

## Data Storage

All data is stored in `~/.local/share/clipsy/`:

| File | Purpose |
|------|---------|
| `clipsy.db` | SQLite database with clipboard entries |
| `images/` | Saved clipboard images (PNG files) |
| `clipsy.log` | Application log |

### What the log records

`clipsy.log` gets a line when Clipsy starts and stops, the Accessibility permission state at startup, and any change to it while running. When something else quits Clipsy (an Apple Event from another app), the stop line names the sender.

```
[INFO] clipsy.lifecycle: Clipsy 1.10.1 starting (pid 4242, Python 3.14.2)
[INFO] clipsy.app: Auto-paste on; Accessibility permission granted
[INFO] clipsy.app: Accessibility permission is now missing
[INFO] clipsy.lifecycle: Clipsy terminating (pid 4242): Apple Event from pid 517 (Script Editor)
```

The permission is re-checked every 10 seconds, so granting it in System Settings takes effect without restarting Clipsy.

## Development

```bash
# Install with dev dependencies
.venv/bin/pip install -e ".[dev]"

# Run tests
.venv/bin/python -m pytest tests/ -v

# Run with coverage
.venv/bin/python -m pytest tests/ --cov=clipsy --cov-report=term-missing
```

The test suite never touches your real login item: a fixture in `tests/conftest.py` points the LaunchAgent paths at a temporary folder and fails any test that would run the real `launchctl`, so running tests does not restart an installed Clipsy.

### Releasing

Releases are automatic. On every push to `main`, the Release workflow runs [python-semantic-release](https://python-semantic-release.readthedocs.io/): `feat:` commits bump the minor version, `fix:` and `perf:` the patch version, and other types (`docs:`, `test:`, `ci:`, `chore:`, `build:`) do not release. A release updates `pyproject.toml`, `src/clipsy/__init__.py` and `CHANGELOG.md`, tags it, publishes to PyPI, and regenerates the Homebrew formula in [brencon/homebrew-clipsy](https://github.com/brencon/homebrew-clipsy) (download URL, checksum, Python version and every dependency) with `scripts/update_homebrew_formula.py`.

## Architecture

```
NSPasteboard → monitor.py → redact.py → storage.py (SQLite) → app.py (menu bar UI)
```

- **`app.py`**: `rumps.App` subclass; renders the menu bar dropdown, handles clicks and search
- **`lifecycle.py`**: Startup and shutdown logging, including who asked Clipsy to quit
- **`monitor.py`**: Polls `NSPasteboard.changeCount()` every 0.5s; detects text, images, and file copies
- **`storage.py`**: SQLite with FTS5 full-text search, SHA-256 deduplication, auto-purge
- **`redact.py`**: Sensitive data detection and masking (API keys, passwords, SSN, credit cards, tokens)
- **`config.py`**: Constants, paths, limits
- **`models.py`**: `ClipboardEntry` dataclass, `ContentType` enum
- **`utils.py`**: Hashing, text truncation, PNG dimension parsing, thumbnail generation, auto-paste and the Accessibility permission check

### Dependencies

- **`rumps`**: macOS menu bar app framework
- **`pyobjc-framework-Cocoa`**: AppKit and Foundation (NSPasteboard, images, events)
- **`pyobjc-framework-Quartz`**: Keyboard event simulation for auto-paste
- **`sqlite3`**: Built into Python

## License

MIT License. See [LICENSE](LICENSE) for details.

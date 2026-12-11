# Project Instructions for Claude Code

> This file is automatically loaded into context when Claude Code starts.
> It serves as the primary interface for providing Claude with project-specific knowledge.

## Project Overview

<!--
Describe your project here. Include:
- What the project does
- Core technologies and frameworks
- Target audience/users
-->

clipsy is a lightweight clipboard history manager for macOS, built as a Python menu bar app.

- **Tech stack**: Python 3.13+ / rumps (menu bar) / pyobjc (NSPasteboard) / SQLite
- **UI**: Menu bar icon with dropdown list of recent clipboard entries
- **Storage**: SQLite with FTS5 full-text search at `~/.local/share/clipsy/clipsy.db`
- **No admin privileges required** — runs as a user-space Python process

## Architecture

- **app.py** — `rumps.App` subclass; renders menu bar UI, handles user clicks, search
- **monitor.py** — Polls `NSPasteboard.changeCount()` every 0.5s via `rumps.timer`; detects text, images, and file copies
- **storage.py** — SQLite layer with CRUD, FTS5 search, deduplication (SHA-256), auto-purge
- **models.py** — `ClipboardEntry` dataclass, `ContentType` enum
- **config.py** — All constants, paths, limits
- **utils.py** — Hashing, text truncation, PNG dimension parsing

Data flow: `NSPasteboard → monitor → storage (SQLite) → app (menu bar UI)`

## Directory Structure

```
├── src/clipsy/           # Application source code
│   ├── __init__.py       # Package version
│   ├── __main__.py       # Entry point (python -m clipsy)
│   ├── app.py            # rumps menu bar application
│   ├── monitor.py        # Clipboard polling via NSPasteboard
│   ├── storage.py        # SQLite database layer
│   ├── models.py         # Data classes
│   ├── config.py         # Constants and paths
│   └── utils.py          # Helper functions
├── tests/                # Test files
├── scripts/              # Utility scripts (LaunchAgent installer)
├── resources/            # Menu bar icon
└── CLAUDE.md             # This file
```

## Development Commands

<!--
Document the essential commands Claude needs to know.
These are the commands Claude will use frequently.
-->

### Setup
```bash
# Create virtual environment and install
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

### Build & Run
```bash
# Run the app (menu bar icon appears)
.venv/bin/python -m clipsy
```

### Testing
```bash
# Run all clipsy tests
.venv/bin/python -m pytest tests/ -v

# Run with coverage
.venv/bin/python -m pytest tests/ --cov=clipsy --cov-report=term-missing

# Run specific test file
.venv/bin/python -m pytest tests/test_storage.py -v
```

### Auto-Start
```bash
# Install LaunchAgent (starts on login)
scripts/install_launchagent.sh install

# Check status
scripts/install_launchagent.sh status

# Uninstall
scripts/install_launchagent.sh uninstall
```

## Code Style & Conventions

<!--
Define your coding standards. Be specific - Claude follows these closely.
-->

### General Principles
- Write clear, self-documenting code
- Prefer explicit over implicit
- Keep functions small and focused
- Follow the single responsibility principle

### Naming Conventions
- **Files**: `snake_case.py`
- **Functions/methods**: `snake_case`
- **Classes**: `PascalCase`
- **Constants**: `SCREAMING_SNAKE_CASE`
- **Private members**: Prefix with `_`

### Code Organization
- Group imports: stdlib, third-party, local (clipsy)
- Keep related code close together

### Comments Policy
- Do NOT add comments that describe "what" the code does
- Only add comments for "why" when the reasoning isn't obvious
- Prefer self-documenting code over comments

## Testing Requirements

<!--
Define testing expectations for new code.
-->

- All new features must include tests
- Test file location: `tests/`
- Naming convention: `test_*.py`
- Use `StorageManager(db_path=":memory:")` for database tests
- Mock `NSPasteboard` for clipboard monitor tests

### Test Structure
```python
class TestFeatureName:
    def test_expected_behavior(self, storage):
        # Arrange
        # Act
        # Assert
```

## Git Workflow

### Commit Messages
Follow conventional commits:
```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

### Branch Naming
- Feature: `feature/[ticket-id]-brief-description`
- Bugfix: `fix/[ticket-id]-brief-description`
- Hotfix: `hotfix/[ticket-id]-brief-description`

## Important Patterns

<!--
Document patterns that are specific to this project.
Include examples when helpful.
-->

### Error Handling
```python
try:
    result = do_something()
except Exception:
    logger.exception("Context about what failed")
    return fallback_value
```

### Key Dependencies
| Library | Purpose |
|---------|---------|
| `rumps` | macOS menu bar app framework |
| `pyobjc-framework-Cocoa` | NSPasteboard clipboard access (transitive via rumps) |
| `sqlite3` | Database (Python stdlib) |

## Common Tasks

<!--
Quick reference for tasks Claude will perform frequently.
-->

### Adding a New Feature
1. Create feature branch
2. Implement with tests
3. Run lint and type checks
4. Create PR with description

### Debugging
- Check logs at: `~/.local/share/clipsy/clipsy.log`
- Database is at: `~/.local/share/clipsy/clipsy.db`
- Images stored at: `~/.local/share/clipsy/images/`

## Known Issues & Gotchas

- **macOS has no clipboard change notification** — polling `NSPasteboard.changeCount()` is the standard approach
- **rumps.timer callbacks run on the main thread** — keep them fast, no blocking I/O
- **The `pasteboard` PyPI package doesn't compile on Python 3.13** — use `pyobjc` NSPasteboard directly instead
- **Images are stored as files, not SQLite BLOBs** — delete the file when deleting the DB entry

## Additional Context Files

<!--
Reference other documentation that Claude should read when relevant.
Use @ syntax to include files dynamically.

Example references (uncomment and modify as needed):
- For API documentation, see: @docs/api.md
- For database schema, see: @docs/schema.md
- For component library, see: @docs/components.md
-->

<!-- Add your project-specific documentation references here -->

---

## Rules for Claude

<!--
These rules improve Claude's performance significantly.
Based on extensive real-world usage patterns.
-->

### Core Principles

1. **Think first, code second**: Before any task, slow down. Read relevant files in the codebase. Build a mental model. Create a to-do list for yourself.

2. **Explain before changing**: Stop and explain your reasoning before making each change. This helps both of us understand the approach.

3. **Keep changes minimal**: Make every task and code change as simple as possible. Only touch the files and code necessary to complete the task.

4. **No lazy shortcuts**: Do not take shortcuts. Do not be lazy. If context is getting long, stay focused - don't hallucinate or skip steps.

5. **Fix root causes**: No temporary fixes or band-aids. Every fix should address the root cause of the problem.

6. **Simplicity over cleverness**: Don't overthink. Don't over-engineer. Don't write more code than necessary. Simple, readable code wins.

### Before Making Changes
1. Search the codebase to understand existing patterns
2. Check for similar implementations to follow
3. Propose a plan for significant changes
4. Ask clarifying questions when requirements are ambiguous

### When Writing Code
- Follow existing patterns in the codebase
- Run tests after changes
- Run linter and type checker
- Keep changes focused and atomic

### When Stuck
- Use `git log` to understand code evolution
- Search for similar patterns in the codebase
- Check docs/ for additional context
- Ask for clarification rather than guessing

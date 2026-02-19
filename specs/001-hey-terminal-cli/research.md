# Research: hey — Terminal AI Helper CLI

**Branch**: `001-hey-terminal-cli` | **Date**: 2026-02-20

## 1. Python Version

**Decision**: Python 3.10+
**Rationale**: The `openai` package requires 3.9+, but 3.9 is past EOL
(October 2025). Python 3.10 is the oldest actively supported version and
ships on Ubuntu 22.04 LTS, ensuring broad compatibility.
**Alternatives considered**:
- Python 3.9: Past EOL. Rejected.
- Python 3.12+: Too aggressive; excludes Ubuntu 22.04 users. Rejected.

## 2. OpenAI Python Package

**Decision**: `openai>=2.0.0` from PyPI (current stable: 2.21.0)
**Rationale**: This is the official, maintained library. The spec
explicitly requires "official OpenAI API only" (FR-002). Uses
`client.chat.completions.create()` for chat requests.
**Alternatives considered**:
- Raw `httpx` calls: No type safety, no retry logic. Rejected.
- `litellm`: Multi-provider wrapper, unnecessary complexity. Rejected.

## 3. CLI Argument Parsing

**Decision**: Manual `sys.argv` parsing (no library)
**Rationale**: The CLI surface is two commands: `hey <prompt...>` and
`hey set config`. This is ~10 lines of `sys.argv` slicing. Adding
argparse/click/typer would be over-engineering.
**Alternatives considered**:
- `argparse`: Struggles with "everything is the prompt" pattern. Rejected.
- `click`: External dependency for 10 lines of logic. Rejected.
- `typer`: Depends on click + typing-extensions. Rejected.

## 4. Loading Indicator

**Decision**: Manual threaded spinner writing to `sys.stderr`
**Rationale**: ~20 lines of stdlib code (`threading` + `sys.stderr`).
Uses braille Unicode spinner characters. Starts on a daemon thread,
stopped with an `Event`. Zero dependencies.
**Alternatives considered**:
- `yaspin`: Good library but adds a dependency for 20 lines. Rejected.
- `halo`: Less maintained. Rejected.
- Static "Thinking..." text: Works but spinner gives better feedback
  during longer waits. Rejected as primary approach.

## 5. Stdin Detection

**Decision**: `sys.stdin.isatty()`
**Rationale**: Standard cross-platform approach. Returns `False` when
stdin is piped or redirected, `True` for interactive terminal. Covers
all spec scenarios including empty pipe fallback.
**Alternatives considered**: None needed — this is the canonical approach.

## 6. Shell History Reading

**Decision**: Backward-seek binary tail reading
**Rationale**: Reads only the last ~8KB of the history file by seeking
from the end, then extracts the last 50 lines. O(1) relative to file
size — handles 100MB+ history files without issue. Detects shell via
`$SHELL` environment variable; strips zsh timestamp prefixes
(`: 1234567890:0;command` format).
**Alternatives considered**:
- `readlines()`: Loads entire file. 100MB histories exist. Rejected.
- `subprocess tail -n 50`: Adds subprocess spawn, not portable. Rejected.
- `deque(open(f), maxlen=50)`: Iterates entire file. Rejected.

## 7. Config Management

**Decision**: stdlib `json` module with `os.makedirs`
**Rationale**: Config has two fields (api_key, model). The spec mandates
JSON at `~/.config/hey/config.json`. No schema validation library needed.
**Alternatives considered**:
- `configparser` (INI): Spec mandates JSON. Rejected.
- `pydantic`: Massive dependency for two string fields. Rejected.

## 8. Packaging

**Decision**: `pyproject.toml` with `[project.scripts]` entry point
**Rationale**: Modern standard. `hey = "hey_cli.main:main"` creates a
`hey` executable on PATH when installed via `pip install .` or
`pipx install .`. Meets SC-001 (install + configure in 2 minutes).
**Alternatives considered**:
- Single script with shebang: Cannot declare dependencies. Rejected.
- `setup.py`: Legacy. Rejected.
- Poetry/Flit/Hatch: Tool-specific lock-in. Rejected.

## 9. Cold Start Performance

**Decision**: Lazy import architecture — defer `import openai` until
after spinner starts
**Rationale**: Python startup + stdlib imports takes ~50ms. The `openai`
import adds ~250ms. By starting the spinner before importing `openai`,
the user sees feedback at ~50ms (well under SC-002's 200ms target). The
total cold start of ~300-350ms is under the 500ms constitution limit.
**Alternatives considered**:
- PyInstaller/Nuitka: Adds build complexity. Rejected.
- Rewrite in Go/Rust: Out of scope. Rejected.

## Summary

| Topic | Decision | Dependency |
|-------|----------|------------|
| Python version | 3.10+ | — |
| OpenAI package | `openai>=2.0.0` | `openai` |
| CLI parsing | `sys.argv` manual | None |
| Spinner | `threading` + `sys.stderr` | None |
| Stdin detection | `sys.stdin.isatty()` | None |
| History reading | Backward seek tail | None |
| Config | `json` stdlib | None |
| Packaging | `pyproject.toml` scripts | `setuptools` |
| Cold start | Lazy import after spinner | Architecture |

**Total external runtime dependencies: 1** (`openai`)

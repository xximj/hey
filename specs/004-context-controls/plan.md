# Implementation Plan: Context Controls

**Branch**: `004-context-controls` | **Date**: 2026-02-22 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/004-context-controls/spec.md`

## Summary

Add visibility, configuration, and security controls to the terminal context that `hey` sends to the LLM. The feature introduces two new commands (`hey debug context`, `hey config context`), automatic secret redaction (on by default), manual context editing via `$EDITOR`, and pattern-based exclusion filters. Context is restructured as a clean JSON array of `{type, content, time}` objects. Two new modules (`context.py`, `redact.py`) handle collection and redaction; existing modules (`main.py`, `config.py`, `history.py`) are modified to support the structured context flow.

## Technical Context

**Language/Version**: Python 3.10+ (existing project)
**Primary Dependencies**: None new (FR-018 — stdlib only). Existing: `openai>=2.0.0`
**Storage**: `~/.config/hey/config.json` (existing config file, extended with `context` key)
**Testing**: pytest (existing)
**Target Platform**: macOS / Linux terminal (existing)
**Project Type**: Single project
**Performance Goals**: Context collection + redaction < 100ms (NFR-001)
**Constraints**: No new dependencies; regex patterns compiled once at module load
**Scale/Scope**: Personal CLI tool; context payloads are small (20 history lines + optional stdin)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Pre-Phase 0 Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Code Quality | PASS | Two new focused modules (`context.py`, `redact.py`). No function > 50 lines. No new dependencies. |
| II. Testing Standards | PASS | TDD workflow. Unit tests for redaction patterns, context collection, config. Integration tests for CLI commands. Coverage ≥ 80%. |
| III. UX Consistency | PASS | New commands follow existing pattern (`hey <verb> <noun>`). Interactive config matches `hey set config` style. Error messages follow existing conventions. |
| IV. Performance | PASS | Regex compiled once at module load. Context collection reads ≤ 20 lines of history. Redaction is string replacement — well under 100ms. |

### Post-Phase 1 Re-check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Code Quality | PASS | `redact.py` has many patterns but each is a simple compiled regex — data, not logic. `context.py` orchestrates collection with clear single-responsibility functions. |
| II. Testing Standards | PASS | Redaction patterns each get dedicated test cases. Context modes each get test cases. Editor flow tested with mocked subprocess. |
| III. UX Consistency | PASS | `hey debug context` follows `hey set config` pattern. `--no-redact`, `--exclude` follow standard CLI flag conventions. Config prompts match existing `run_config` style. |
| IV. Performance | PASS | No file I/O beyond existing history reading. No network calls for debug/config commands. Regex compilation is one-time cost at import. |

**Gate result**: PASS — no violations. Complexity Tracking table not needed.

## Project Structure

### Documentation (this feature)

```text
specs/004-context-controls/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── cli-interface.md # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/hey_cli/
├── __init__.py          # (existing, empty)
├── main.py              # Modified: new command routing, flag parsing, structured context
├── api.py               # (existing, unchanged)
├── config.py            # Modified: run_context_config() for context settings
├── history.py           # Modified: return (command, timestamp) tuples
├── render.py            # (existing, unchanged)
├── spinner.py           # (existing, unchanged)
├── context.py           # NEW: context collection, exclusions, editor flow
└── redact.py            # NEW: secret detection and redaction

tests/
├── unit/
│   ├── test_main.py     # Modified: tests for new commands and flags
│   ├── test_config.py   # Modified: tests for context config
│   ├── test_history.py  # Modified: tests for timestamp extraction
│   ├── test_context.py  # NEW: context collection, mode, exclusions, editor
│   ├── test_redact.py   # NEW: redaction patterns, levels, bypass
│   ├── test_api.py      # (existing, unchanged)
│   ├── test_render.py   # (existing, unchanged)
│   └── test_spinner.py  # (existing, unchanged)
└── integration/
    ├── test_cli.py      # (existing, unchanged)
    └── test_context_cli.py  # NEW: end-to-end context command tests
```

**Structure Decision**: Single project layout (existing). Two new source modules and three new test modules. No structural changes to the repository.

## Complexity Tracking

> No constitution violations — table not needed.

# Implementation Plan: Context Injection Fixes

**Branch**: `005-context-injection-fixes` | **Date**: 2026-02-22 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/005-context-injection-fixes/spec.md`

## Summary

Fix and enrich the context injection pipeline for the `hey` CLI. Six changes: (1) inject both the originating command and output for piped input via process tree inspection, (2) replace shell history parsing with a `hey init` shell hook that captures command+stdout+stderr+exit code to session-scoped JSONL files, (3) switch all timestamps to short `YY-MM-DD-HH:MM:SS` format, (4) ensure history context is always sent for non-piped requests, (5) scope history to the current terminal session with automatic flush on new sessions, (6) rename `hey set config` to `hey config api`.

## Technical Context

**Language/Version**: Python 3.10+ (existing project)
**Primary Dependencies**: `openai>=2.0.0` (existing, sole external runtime dep). No new dependencies — all new code uses stdlib only.
**Storage**: File-based — `~/.config/hey/sessions/<session-id>.jsonl` (session history), `~/.config/hey/config.json` (config)
**Testing**: pytest, pytest-cov, ruff
**Target Platform**: macOS (primary), Linux (secondary). Both must be supported.
**Project Type**: Single CLI project
**Performance Goals**: Interactive ops <100ms p95 (constitution). Process tree detection adds ~2-25ms via `ps`.
**Constraints**: No new pip dependencies. Shell hook must not break interactive programs. Output capture adds minimal latency to each command.
**Scale/Scope**: Single-user CLI tool. Session history files are small (one session's worth of commands).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Code Quality — PASS

- No new external dependencies. All new modules use stdlib only.
- New modules (`pipeline.py`, `init_cmd.py`, `timestamp.py`) each have a single responsibility.
- Existing modules (`history.py`, `context.py`, `config.py`, `main.py`) receive focused modifications.

### II. Testing Standards — PASS

- TDD approach: tests written before implementation for each module.
- Each user story has acceptance tests mapped to integration tests.
- Unit tests for: pipeline detection, timestamp formatting, JSONL reading, shell hook generation, config rename.
- Integration tests for: full CLI flows with piped/non-piped context.

### III. UX Consistency — PASS

- `hey config api` follows existing `hey config context` pattern.
- `hey init` follows standard CLI init pattern (conda init, rbenv init, nvm init).
- Error messages for missing hook/session file are actionable ("Run `hey init` to set up shell integration").
- `hey config` without subcommand shows available options.

### IV. Performance — PASS

- Process tree detection via `ps -o pid,args -g PGID`: ~2ms (macOS targeted query).
- Session JSONL read: ~1ms for typical session sizes.
- Short timestamp formatting: negligible.
- Shell hook overhead per command: ~5-15ms (write one JSONL line + output capture via fd redirection).

## Project Structure

### Documentation (this feature)

```text
specs/005-context-injection-fixes/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (internal contracts)
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/hey_cli/
├── __init__.py          # Unchanged
├── main.py              # Updated: route hey init, hey config api, remove hey set config
├── context.py           # Updated: read session JSONL, format with stdout/stderr, short timestamps
├── history.py           # Rewritten: read session JSONL files instead of shell history
├── config.py            # Updated: run_config → hey config api routing
├── redact.py            # Updated: redact stdout/stderr content in context items
├── api.py               # Unchanged
├── render.py            # Unchanged
├── spinner.py           # Unchanged
├── pipeline.py          # New: detect piped command via process tree (ps)
├── init_cmd.py          # New: hey init — generate and install shell hook
└── timestamp.py         # New: short timestamp formatting (YY-MM-DD-HH:MM:SS)

tests/
├── unit/
│   ├── test_pipeline.py     # New: process tree detection tests
│   ├── test_init_cmd.py     # New: shell hook generation tests
│   ├── test_timestamp.py    # New: short timestamp tests
│   ├── test_history.py      # Updated: JSONL reading tests
│   ├── test_context.py      # Updated: new context format tests
│   ├── test_config.py       # Updated: hey config api tests
│   ├── test_redact.py       # Updated: stdout/stderr redaction tests
│   ├── test_main.py         # Updated: new command routing tests
│   ├── test_api.py          # Unchanged
│   ├── test_render.py       # Unchanged
│   └── test_spinner.py      # Unchanged
├── integration/
│   ├── test_cli.py          # Updated: hey init, hey config api flows
│   └── test_context_cli.py  # Updated: piped context, session history flows
└── benchmark_context.py     # Updated: benchmark new context pipeline
```

**Structure Decision**: Existing single-project structure maintained. Three new modules added to `src/hey_cli/` — each under 50 lines with single responsibility. No new directories needed.

## Complexity Tracking

> No constitution violations. No entries needed.

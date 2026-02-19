# Implementation Plan: hey — Terminal AI Helper CLI

**Branch**: `001-hey-terminal-cli` | **Date**: 2026-02-20 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-hey-terminal-cli/spec.md`

## Summary

Build a minimal terminal CLI named `hey` that accepts free-form prompts,
gathers recent terminal context (piped stdin or shell history), sends
the prompt to the OpenAI API, and prints only the assistant's answer to
stdout. A single `hey set config` subcommand provides interactive
configuration. The tool uses Python 3.10+ with the official `openai`
package as its only external runtime dependency. Lazy imports ensure
the loading spinner appears within 50ms of invocation.

## Technical Context

**Language/Version**: Python 3.10+
**Primary Dependencies**: `openai>=2.0.0` (sole external runtime dependency)
**Storage**: Local JSON file at `~/.config/hey/config.json`
**Testing**: `pytest` with `pytest-cov` for coverage reporting
**Target Platform**: macOS / Linux (any POSIX system with Python 3.10+)
**Project Type**: Single project
**Performance Goals**: Spinner visible within 50ms; cold start < 500ms
**Constraints**: < 200ms to loading indicator (SC-002); only 1 external
dependency; no subcommands beyond `hey <prompt...>` and `hey set config`
**Scale/Scope**: Single-user CLI tool; ~300 lines of Python

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Code Quality | PASS | Single responsibility per module (main, config, spinner, history, api). No function exceeds 50 lines. One external dependency (`openai`) documented here. YAGNI enforced: no plugins, no session management, no extra subcommands. |
| II. Testing Standards | PASS | TDD required. Each user story gets acceptance tests. Unit tests for config, history, spinner modules. Integration test for API call with mocked client. Coverage target ≥ 80%. |
| III. UX Consistency | PASS | Consistent error format: human-readable messages on stderr with actionable next step. Single interaction pattern: prompt → spinner → answer. All output follows stdout/stderr separation. |
| IV. Performance | PASS | Lazy import architecture: spinner starts at ~50ms (before `openai` import). Backward-seek history reading is O(1) for large files. Cold start < 500ms verified by benchmark. |

No violations. Complexity Tracking table not required.

## Project Structure

### Documentation (this feature)

```text
specs/001-hey-terminal-cli/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (CLI interface spec)
│   └── cli-interface.md
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/
└── hey_cli/
    ├── __init__.py
    ├── main.py          # Entry point, argument routing
    ├── config.py         # Config load/save/interactive setup
    ├── spinner.py        # Threaded stderr spinner
    ├── history.py        # Shell history detection and tail reading
    └── api.py            # OpenAI API call wrapper

tests/
├── unit/
│   ├── test_config.py
│   ├── test_spinner.py
│   ├── test_history.py
│   └── test_api.py
└── integration/
    └── test_cli.py       # End-to-end CLI invocation tests

pyproject.toml            # Package metadata + entry point
```

**Structure Decision**: Single project layout. The CLI has five small
modules under `src/hey_cli/` with tests mirroring the source structure.
No web/mobile components. No separate backend/frontend.

## Complexity Tracking

> No Constitution Check violations. Table intentionally left empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| *(none)* | | |

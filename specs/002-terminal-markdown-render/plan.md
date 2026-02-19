# Implementation Plan: Terminal Markdown Rendering

**Branch**: `002-terminal-markdown-render` | **Date**: 2026-02-20 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-terminal-markdown-render/spec.md`

## Summary

Add a minimal Markdown-to-ANSI renderer to the `hey` CLI so that AI
responses containing headings, bold/italic, code blocks, inline code,
lists, and horizontal rules are displayed with clean terminal formatting.
The renderer is a single pure-Python module (~80 lines) using only ANSI
escape codes — zero new dependencies. When stdout is piped, ANSI codes
are stripped automatically.

## Technical Context

**Language/Version**: Python 3.10+ (existing project)
**Primary Dependencies**: None new (FR-012 — stdlib only)
**Storage**: N/A
**Testing**: `pytest` with `pytest-cov` (existing)
**Target Platform**: macOS / Linux (any POSIX terminal with ANSI support)
**Project Type**: Single project (existing `src/hey_cli/` package)
**Performance Goals**: < 10ms rendering overhead for 2000-char response
**Constraints**: No external dependencies; no full TUI frameworks; output
must remain clean when piped; minimal styling only
**Scale/Scope**: Single new module (~80 lines) + integration into main.py

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Code Quality | PASS | Single module `render.py` with clear responsibility. No new dependencies (FR-012). Functions stay under 50 lines. Regex patterns compiled as module-level constants. |
| II. Testing Standards | PASS | TDD approach. Unit tests for each Markdown element. Integration test for piped-output stripping. Coverage target ≥ 80%. |
| III. UX Consistency | PASS | Formatting follows established terminal conventions (bold headings, dim code borders, reverse inline code). Piped output strips ANSI — consistent with Unix tool expectations. New UX pattern documented in this plan. |
| IV. Performance | PASS | Regex line-by-line rendering benchmarked at ~0.1ms for 2000 chars — well under the 10ms budget and 100ms p95 constitution limit. |

No violations. Complexity Tracking table not required.

## Project Structure

### Documentation (this feature)

```text
specs/002-terminal-markdown-render/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── render-contract.md
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/
└── hey_cli/
    ├── __init__.py      # (existing)
    ├── main.py          # Modified: call render() before print
    ├── config.py        # (existing, unchanged)
    ├── spinner.py       # (existing, unchanged)
    ├── history.py       # (existing, unchanged)
    ├── api.py           # (existing, unchanged)
    └── render.py        # NEW: Markdown-to-ANSI renderer

tests/
├── unit/
│   ├── test_render.py   # NEW: unit tests for render module
│   └── ...              # (existing tests unchanged)
└── integration/
    └── test_cli.py      # Modified: add piped-output test
```

**Structure Decision**: Adds one new module `render.py` to the existing
package. No structural changes. The renderer is called from `main.py`
before printing the answer.

## Complexity Tracking

> No Constitution Check violations. Table intentionally left empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| *(none)* | | |

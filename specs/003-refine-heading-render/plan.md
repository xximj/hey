# Implementation Plan: Refine Heading & Italic Rendering

**Branch**: `003-refine-heading-render` | **Date**: 2026-02-22 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-refine-heading-render/spec.md`

## Summary

Modify the existing `render.py` module to (1) change heading rendering
to preserve the `#` prefix, keep bold, and add an underline below
(double `═` for H1, single `─` for H2+), removing the blank line
before; and (2) remove italic rendering entirely so `*text*` passes
through unchanged. This is a ~20-line change to one existing file plus
test updates.

## Technical Context

**Language/Version**: Python 3.10+ (existing project)
**Primary Dependencies**: None new
**Storage**: N/A
**Testing**: `pytest` with `pytest-cov` (existing)
**Target Platform**: macOS / Linux
**Project Type**: Single project (existing `src/hey_cli/` package)
**Performance Goals**: No change — rendering stays under 10ms
**Constraints**: Modify only `render.py` and tests; no new files
**Scale/Scope**: ~20 lines changed in `render.py`, ~30 lines changed in tests

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Code Quality | PASS | Changes confined to `render.py`. Removing italic regex simplifies code. No new dependencies. |
| II. Testing Standards | PASS | TDD: update heading tests first (new underline assertions), remove italic tests, add new edge case tests. Coverage stays ≥ 80%. |
| III. UX Consistency | PASS | Heading style change documented. Underline convention is standard (Markdown setext headers use same pattern). Piped output preserves `#` prefix + underlines. |
| IV. Performance | PASS | Removing italic regex is a net performance gain. Adding one underline line per heading is negligible. |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/003-refine-heading-render/
├── plan.md
├── research.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
└── hey_cli/
    └── render.py        # MODIFIED: heading style + remove italic

tests/
└── unit/
    └── test_render.py   # MODIFIED: update heading + italic tests
```

**Structure Decision**: No new files. Two existing files modified.

## Complexity Tracking

> No violations. Table intentionally left empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| *(none)* | | |

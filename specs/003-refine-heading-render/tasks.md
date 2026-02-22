# Tasks: Refine Heading & Italic Rendering

**Input**: Design documents from `/specs/003-refine-heading-render/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md

**Tests**: Included — plan.md explicitly specifies TDD approach ("update heading tests first").

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Include exact file paths in descriptions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

No setup tasks required. This feature modifies an existing project with no new dependencies or files.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

No foundational tasks required. Both user stories modify existing files (`render.py` and `test_render.py`) with no new infrastructure.

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Updated Heading Style with Underlines (Priority: P1) 🎯 MVP

**Goal**: Render headings as bold text preserving the `#` prefix, followed by an underline on the next line (`═══` for H1, `───` for H2+). Remove the blank line previously inserted before headings.

**Independent Test**: Pass text with `# H1` and `## H2` to `render()` and verify `#` prefix is preserved, text is bold, H1 has `═` underline, H2 has `─` underline, underline length matches visible heading text length.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T001 [US1] Rewrite existing heading tests (`test_heading_h1`, `test_heading_h2`, `test_heading_h3`) to assert new behavior: output preserves `#` prefix (e.g. `# Main Title` renders with `#` visible), text is bold, and an underline follows the heading line — `═` (U+2550) repeated for H1, `─` (U+2500) repeated for H2/H3 — in `tests/unit/test_render.py`
- [x] T002 [US1] Rewrite `test_heading_blank_line_before` to assert the opposite: headings now have NO blank line inserted before them, and replace with a test that confirms heading text followed directly by underline in `tests/unit/test_render.py`
- [x] T003 [US1] Add new heading edge case tests in `tests/unit/test_render.py`: (a) heading as first line of response has underline directly below with no leading blank; (b) two consecutive headings each get their own underline; (c) H4 (`####`) gets single-line underline (`─`); (d) underline length equals visible heading text length including `#` prefix and space; (e) piped output (no ANSI) still shows `#` prefix and underline characters but no bold escape codes

### Implementation for User Story 1

- [x] T004 [US1] Modify heading rendering in `src/hey_cli/render.py`: change the heading branch (line ~71-78) to (a) preserve full `#` prefix and space in output (e.g., `# Getting Started`), (b) wrap entire heading line in `_BOLD`/`_RESET` when `use_ansi` is True, (c) append an underline line using `═` (U+2550) repeated for H1 or `─` (U+2500) repeated for H2-H4, with length matching the visible text (len of `# prefix + space + heading text`), (d) remove the `if out: out.append("")` blank-line-before logic
- [x] T005 [US1] Run heading-related tests (`pytest tests/unit/test_render.py -k heading`) and verify all pass

**Checkpoint**: At this point, headings render with `#` prefix, bold, underline, and no blank line before. Independently testable.

---

## Phase 4: User Story 2 — Remove Italic Rendering (Priority: P1)

**Goal**: Remove italic ANSI rendering so `*text*` passes through unchanged. Only bold (`**text**`) and other elements continue to be rendered.

**Independent Test**: Pass `*italic*` text to the renderer and verify asterisks and text are displayed unchanged with no ANSI formatting applied.

### Tests for User Story 2

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T006 [US2] Rewrite `test_inline_italic` in `tests/unit/test_render.py` to assert that `*italic*` passes through unchanged — output contains literal `*italic*` with no ANSI codes applied. Add a new test `test_bold_and_italic_coexistence` verifying `**bold** and *italic*` renders bold with ANSI but leaves `*italic*` as raw text

### Implementation for User Story 2

- [x] T007 [US2] Remove italic rendering from `src/hey_cli/render.py`: (a) delete the `_ITALIC` constant (line 8), (b) delete the `_RE_ITALIC` compiled regex (line 14), (c) remove both `_RE_ITALIC.sub(...)` calls from `_inline()` — the ANSI branch (line 34) and the plain branch (line 38)
- [x] T008 [US2] Run italic-related tests (`pytest tests/unit/test_render.py -k italic`) and verify all pass

**Checkpoint**: At this point, `*text*` passes through unchanged. Bold and all other rendering unaffected. Independently testable.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Verify no regressions across all rendering features

- [x] T009 Run full test suite (`pytest tests/unit/test_render.py -v`) and verify all tests pass with no regressions to bold, code blocks, inline code, lists, or horizontal rules
- [x] T010 Run linter (`ruff check src/hey_cli/render.py tests/unit/test_render.py`) and fix any issues

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Skipped — existing project
- **Foundational (Phase 2)**: Skipped — no new infrastructure
- **US1 (Phase 3)**: Can start immediately
- **US2 (Phase 4)**: Can start after US1 (both modify same files; sequential avoids merge conflicts)
- **Polish (Phase 5)**: Depends on both US1 and US2 being complete

### User Story Dependencies

- **User Story 1 (P1)**: No dependencies — can start immediately
- **User Story 2 (P1)**: Logically independent but modifies same files as US1; execute sequentially to avoid conflicts

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Implementation tasks follow test tasks
- Verification run after implementation

### Parallel Opportunities

- T001 and T002 and T003 are all test additions in the same file — execute sequentially
- T006 (US2 tests) and T007 (US2 implementation) — sequential (TDD)
- US1 and US2 touch the same two files — execute sequentially (not parallelizable)

---

## Parallel Example: User Story 1

```bash
# No parallel opportunities within US1 — all tasks modify the same two files
# Execute sequentially: T001 → T002 → T003 → T004 → T005
```

## Parallel Example: User Story 2

```bash
# No parallel opportunities within US2 — all tasks modify the same two files
# Execute sequentially: T006 → T007 → T008
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 3: User Story 1 (heading underlines)
2. **STOP and VALIDATE**: Run `pytest tests/unit/test_render.py -k heading -v`
3. Headings now render with `#` prefix, bold, and underline — usable immediately

### Incremental Delivery

1. Add User Story 1 → Test independently → Commit (heading style)
2. Add User Story 2 → Test independently → Commit (remove italic)
3. Run full suite → Verify no regressions → Ready for merge

---

## Notes

- Both user stories modify the same two files: `src/hey_cli/render.py` and `tests/unit/test_render.py`
- Total scope: ~20 lines changed in render.py, ~30 lines changed in tests (per plan.md)
- No new files, no new dependencies
- Unicode characters: `═` (U+2550) for H1 underline, `─` (U+2500) for H2-H4 underline
- Commit after each user story for clean git history

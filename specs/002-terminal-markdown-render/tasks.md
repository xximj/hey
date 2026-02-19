# Tasks: Terminal Markdown Rendering

**Input**: Design documents from `/specs/002-terminal-markdown-render/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Included per Constitution Principle II (Testing Standards — TDD mandatory).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- Package: `src/hey_cli/`
- Tests: `tests/unit/`, `tests/integration/`

## Phase 1: Setup

**Purpose**: Scaffold the new module and ANSI utility constants

- [ ] T001 Create `src/hey_cli/render.py` with module docstring, ANSI constant definitions (`_BOLD`, `_ITALIC`, `_DIM`, `_REVERSE`, `_RESET`), compiled regex patterns (`_RE_BOLD`, `_RE_ITALIC`, `_RE_CODE`), and the `_use_ansi()` detection function (isatty + NO_COLOR + FORCE_COLOR)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core rendering functions that all user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

### Tests (write FIRST, ensure they FAIL)

- [ ] T002 [P] Write unit tests for `_use_ansi()` in `tests/unit/test_render.py`: test returns True when stdout is a tty, returns False when piped, returns False when `NO_COLOR` is set, returns True when `FORCE_COLOR` is set even if piped
- [ ] T003 [P] Write unit tests for `_inline()` in `tests/unit/test_render.py`: test bold rendering, italic rendering, inline code rendering, plain text passthrough, unclosed markers passthrough

### Implementation

- [ ] T004 Implement `_inline(line, use_ansi)` in `src/hey_cli/render.py`: apply `_RE_BOLD`, `_RE_ITALIC`, `_RE_CODE` substitutions with ANSI codes when `use_ansi=True`, strip markers only when `use_ansi=False` (pass T002, T003 tests)
- [ ] T005 Implement `render(text)` skeleton in `src/hey_cli/render.py`: call `_use_ansi()`, split text into lines, iterate with `in_fence` state tracking, delegate to `_inline()` for non-fence lines, return joined result (stub element-specific logic for now)

**Checkpoint**: `render()` callable, ANSI detection works, inline formatting works

---

## Phase 3: User Story 1 — Render Headings and Bold/Italic (Priority: P1) MVP

**Goal**: Headings render as bold with blank line before; bold/italic text formatted with ANSI

**Independent Test**: Pass text with `## Heading` and `**bold**` to `render()`, verify ANSI codes present and raw markers absent

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T006 [P] [US1] Write tests for heading rendering in `tests/unit/test_render.py`: test `# Heading` → bold text with blank line before and `#` removed, test `## Sub` and `### Sub`, test heading with inline bold inside
- [ ] T007 [P] [US1] Write tests for plain text passthrough in `tests/unit/test_render.py`: test text with no Markdown returns unchanged, test empty string returns empty string

### Implementation for User Story 1

- [ ] T008 [US1] Add heading detection in `render()` in `src/hey_cli/render.py`: match `^#{1,4} ` at line start, emit bold text with blank line before, strip `#` markers (FR-001)
- [ ] T009 [US1] Verify bold and italic work end-to-end via `_inline()` integration in `src/hey_cli/render.py`: bold (`**text**`) → ANSI bold (FR-002), italic (`*text*`) → ANSI italic (FR-003), malformed markers pass through (FR-011)

**Checkpoint**: Headings, bold, italic render correctly. Plain text unchanged. MVP functional.

---

## Phase 4: User Story 2 — Render Code Blocks and Inline Code (Priority: P1)

**Goal**: Fenced code blocks render with dim `│` left-border; inline code renders with reverse video

**Independent Test**: Pass text with `` ``` `` fenced block and `` `inline` `` to `render()`, verify code block has border, inline code has reverse styling, no markers visible

### Tests for User Story 2

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T010 [P] [US2] Write tests for fenced code blocks in `tests/unit/test_render.py`: test fence markers removed, test code lines get `│` left border, test language tag stripped, test internal whitespace preserved, test Markdown inside code block NOT rendered (FR-009)
- [ ] T011 [P] [US2] Write tests for inline code in `tests/unit/test_render.py`: test backticks removed, test content has reverse video ANSI code, test inline code within a sentence

### Implementation for User Story 2

- [ ] T012 [US2] Add fenced code block handling in `render()` in `src/hey_cli/render.py`: detect `` ``` `` lines to toggle `in_fence`, skip fence lines from output, format code lines as `  │ {line}` with dim border when `use_ansi=True` or `  {line}` when piped (FR-004, FR-009)
- [ ] T013 [US2] Verify inline code rendering via `_inline()` in `src/hey_cli/render.py`: `` `text` `` → reverse video ANSI (FR-005), already handled by `_RE_CODE` regex from T004

**Checkpoint**: Code blocks and inline code render correctly. Content inside fences is literal.

---

## Phase 5: User Story 3 — Render Lists and Horizontal Rules (Priority: P2)

**Goal**: Bullet lists show `•` with indent; numbered lists show numbers with indent; `---` renders as separator line

**Independent Test**: Pass text with `- item`, `1. item`, and `---` to `render()`, verify bullet character, consistent indentation, and separator line

### Tests for User Story 3

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T014 [P] [US3] Write tests for list rendering in `tests/unit/test_render.py`: test `- item` → `  • item`, test `1. item` → `  1. item`, test inline formatting within list items
- [ ] T015 [P] [US3] Write tests for horizontal rule in `tests/unit/test_render.py`: test `---` → `─` repeated line (40 chars), test `***` and `___` also render as rules

### Implementation for User Story 3

- [ ] T016 [US3] Add unordered list detection in `render()` in `src/hey_cli/render.py`: match `^(\s*)[-*+] ` at line start, emit `  • {content}` with inline formatting applied (FR-006)
- [ ] T017 [US3] Add ordered list detection in `render()` in `src/hey_cli/render.py`: match `^(\s*)(\d+)[.)] ` at line start, emit `  {number}. {content}` with inline formatting applied (FR-007)
- [ ] T018 [US3] Add horizontal rule detection in `render()` in `src/hey_cli/render.py`: match `^[-*_]{3,}$` on stripped line, emit `─` × 40 (FR-008)

**Checkpoint**: All Markdown elements render correctly. All user stories complete.

---

## Phase 6: Integration & Polish

**Purpose**: Wire renderer into main.py, verify piped output, final validation

- [ ] T019 Integrate renderer into `src/hey_cli/main.py`: replace `print(answer)` with `from hey_cli.render import render` and `print(render(answer))` per contracts/render-contract.md
- [ ] T020 [P] Write integration test for piped output in `tests/integration/test_cli.py`: mock OpenAI client, invoke main with `stdout.isatty()=False`, assert zero ANSI escape codes in stdout (FR-010, SC-003)
- [ ] T021 [P] Write integration test for terminal output in `tests/integration/test_cli.py`: mock OpenAI client returning Markdown, invoke main with `stdout.isatty()=True`, assert ANSI codes present in output
- [ ] T022 Run `pytest --cov=hey_cli --cov-fail-under=80` and verify coverage >= 80% across all modules including `render.py`
- [ ] T023 Verify existing tests still pass (no regressions from `main.py` change)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational — no dependencies on other stories
- **US2 (Phase 4)**: Depends on Foundational — can run in parallel with US1
- **US3 (Phase 5)**: Depends on Foundational — can run in parallel with US1/US2
- **Integration (Phase 6)**: Depends on ALL user stories complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational — independent
- **User Story 2 (P1)**: Can start after Foundational — independent
- **User Story 3 (P2)**: Can start after Foundational — independent

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Element-specific logic before integration
- Story complete before moving to next

### Parallel Opportunities

- **Phase 2**: T002 and T003 can run in parallel (different test groups)
- **Phase 3**: T006 and T007 can run in parallel
- **Phase 4**: T010 and T011 can run in parallel
- **Phase 5**: T014 and T015 can run in parallel
- **Phase 6**: T020 and T021 can run in parallel
- **Cross-phase**: US1, US2, US3 can all run in parallel after Foundational

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: headings + bold/italic render correctly
5. Integrate into main.py and test

### Incremental Delivery

1. Setup + Foundational → renderer callable
2. User Story 1 → headings + emphasis → MVP
3. User Story 2 → code blocks + inline code
4. User Story 3 → lists + horizontal rules
5. Integration + Polish → wire into main.py, coverage, regression check

---

## Notes

- [P] tasks = different files or test groups, no dependencies
- [Story] label maps task to specific user story for traceability
- All user stories are independent and can run in parallel after Foundational
- All rendering logic stays in `render.py` — only `main.py` integration change
- No new dependencies — stdlib only (FR-012)

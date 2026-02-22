# Tasks: Context Controls

**Input**: Design documents from `/specs/004-context-controls/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli-interface.md

**Tests**: Included (constitution mandates TDD — Red-Green-Refactor cycle).

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/hey_cli/`, `tests/unit/`, `tests/integration/` at repository root

---

## Phase 1: Setup

**Purpose**: Create new module and test stubs for context controls feature

- [x] T001 Create module stubs `src/hey_cli/context.py` and `src/hey_cli/redact.py` with docstrings
- [x] T002 [P] Create test stubs `tests/unit/test_context.py` and `tests/unit/test_redact.py`
- [x] T003 [P] Create integration test stub `tests/integration/test_context_cli.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Structured context collection pipeline that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 [P] Write tests for zsh extended-history timestamp parsing and bash `#epoch` parsing in `tests/unit/test_history.py` — cover: zsh `: epoch:duration;cmd` format, bash `#epoch` interleaved lines, entries without timestamps → `None`, return type is `list[tuple[str, str | None]]`
- [x] T005 [P] Write tests for `ContextItem` creation, `collect_context()` modes (`auto`/`history`/`stdin`), and `format_context_message()` output in `tests/unit/test_context.py` — cover: history-only mode, stdin-only mode, auto mode with/without tty, chronological ordering (FR-007), `type` restricted to `history`/`stdin` (FR-006)
- [x] T006 Update `read_last_n_lines()` in `src/hey_cli/history.py` to return `list[tuple[str, str | None]]` — parse zsh `: epoch:duration;cmd` into `(cmd, ISO-8601 UTC)` tuples, parse bash `#epoch` lines, return `(cmd, None)` when no timestamp available (passes T004 tests)
- [x] T007 Implement `ContextItem` dict helpers, `collect_context(config, stdin_data)`, and `format_context_message(items)` in `src/hey_cli/context.py` — `collect_context` reads config `mode` and `history_limit` (default 20), builds `list[ContextItem]` dicts with `type`/`content`/`time` fields (passes T005 tests)
- [x] T008 Refactor `_run_prompt()` in `src/hey_cli/main.py` to use `collect_context()` → `format_context_message()` pipeline, add flag extraction skeleton for `--no-redact`/`--exclude`/`--exclude-file`/`--no-context`/`--raw`/`--edit`, add command routing for `hey debug context` and `hey config context` subcommands

**Checkpoint**: Structured context pipeline works end-to-end. `hey "question"` still functions with new structured context internally.

---

## Phase 3: User Story 1 — Debug Context Inspection (Priority: P1) 🎯 MVP

**Goal**: Users can see the exact JSON context payload via `hey debug context` without making an API call.

**Independent Test**: Run `hey debug context` with known shell history and verify valid JSON output with `type`/`content`/`time` fields. Run with `--raw` and verify single-line JSON.

### Tests for User Story 1

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T009 [P] [US1] Write tests for `hey debug context` handler in `tests/unit/test_main.py` — cover: outputs pretty-printed JSON to stdout, no API call made, works without API key configured (acceptance scenarios 1, 3, 4)
- [x] T010 [P] [US1] Write test for `--raw` flag producing minified JSON in `tests/unit/test_main.py` (acceptance scenario 2)

### Implementation for User Story 1

- [x] T011 [US1] Implement `hey debug context` command handler in `src/hey_cli/main.py` — collect context via pipeline, `json.dumps(items, indent=2)` to stdout, exit without API call
- [x] T012 [US1] Implement `--raw` flag: when present, output `json.dumps(items, separators=(",", ":"))` instead in `src/hey_cli/main.py`
- [x] T013 [US1] Write end-to-end test in `tests/integration/test_context_cli.py` — subprocess run of `hey debug context`, verify valid JSON output, verify `--raw` produces single-line output, verify piped stdin appears as `type: "stdin"` item. **Negative path**: verify malformed subcommand (e.g., `hey debug foo`) exits with error message

**Checkpoint**: `hey debug context` and `hey debug context --raw` produce correct JSON. No API key required.

---

## Phase 4: User Story 2 — Context Configuration (Priority: P1)

**Goal**: Users can configure context collection preferences via `hey config context` with settings persisted in `~/.config/hey/config.json`.

**Independent Test**: Run `hey config context`, set `history_limit` to 5, then run `hey debug context` and verify only 5 history items appear.

### Tests for User Story 2

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T014 [P] [US2] Write tests for `run_context_config()` in `tests/unit/test_config.py` — cover: interactive prompts show current values, valid input updates config, Enter preserves existing values, invalid input rejected, settings saved under `"context"` key (acceptance scenarios 1, 5)
- [x] T015 [P] [US2] Write tests for config-driven `collect_context()` in `tests/unit/test_context.py` — cover: `history_limit=10` caps to 10 items (scenario 2), `mode=stdin` skips history (scenario 3), `mode=history` ignores stdin (scenario 4)

### Implementation for User Story 2

- [x] T016 [US2] Implement `run_context_config()` in `src/hey_cli/config.py` — interactive prompts for `history_limit` (int, 1–500), `mode` (auto/history/stdin), `redact` (true/false), `redact_level` (basic/aggressive), show current values, save under `config["context"]`
- [x] T017 [US2] Wire `hey config context` command routing in `src/hey_cli/main.py` — dispatch to `run_context_config()`
- [x] T018 [US2] Apply `history_limit` and `mode` settings in `collect_context()` in `src/hey_cli/context.py` — pass `history_limit` to `read_last_n_lines()`, respect `mode` for source selection
- [x] T019 [US2] Write end-to-end test in `tests/integration/test_context_cli.py` — set config via file, run `hey debug context`, verify `history_limit` and `mode` take effect. **Negative path**: verify invalid `history_limit` (e.g., 0, -1, "abc") is rejected with actionable error

**Checkpoint**: `hey config context` persists settings. `hey debug context` respects configured `history_limit` and `mode`.

---

## Phase 5: User Story 3 — Automatic Secret Redaction (Priority: P1)

**Goal**: Secrets in context are automatically replaced with `[REDACTED]` before sending to the API. Redaction is on by default.

**Independent Test**: Create history containing `export MY_API_KEY=secret123` and `sk-proj-abc123def456`, run `hey debug context`, verify both values show `[REDACTED]`.

### Tests for User Story 3

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T020 [P] [US3] Write tests for basic `redact(text, level="basic")` in `tests/unit/test_redact.py` — one test per FR-009 pattern: OpenAI keys (`sk-*`), AWS keys (`AKIA*`/`ASIA*`), GitHub tokens (`ghp_*`), Anthropic keys (`sk-ant-*`), Slack tokens, Stripe keys, Google API keys, shell `export VAR_KEY=value`, config `password=value`, connection strings, JWT tokens, PEM private keys
- [x] T021 [P] [US3] Write tests for aggressive `redact(text, level="aggressive")` in `tests/unit/test_redact.py` — hex strings >32 chars (excluding 40/64 char git SHAs), base64 blobs >40 chars near sensitive keywords
- [x] T022 [P] [US3] Write tests for `redact_context(items, level)` in `tests/unit/test_redact.py` — cover: items are redacted in place, items with fully-redacted content kept as `[REDACTED]`, `--no-redact` bypass

### Implementation for User Story 3

- [x] T023 [US3] Implement basic redaction patterns as module-level compiled regexes in `src/hey_cli/redact.py` — all FR-009 patterns from research R-001, `redact(text, level="basic") → str` replaces values with `[REDACTED]` (NFR-002: compile once at import)
- [x] T024 [US3] Implement aggressive redaction patterns in `src/hey_cli/redact.py` — FR-010 hex/base64 with false-positive mitigation (exclude git SHA1/SHA256, gate base64 on nearby sensitive keywords)
- [x] T025 [US3] Implement `redact_context(items, level="basic") → list[ContextItem]` in `src/hey_cli/redact.py` — apply `redact()` to each item's `content` field, preserve items where content becomes empty (set to `[REDACTED]`)
- [x] T026 [US3] Implement `--no-redact` flag handling in `src/hey_cli/main.py` — when flag present, skip `redact_context()` call in prompt flow
- [x] T027 [US3] Integrate redaction into `_run_prompt()` flow in `src/hey_cli/main.py` — after `collect_context()`, call `redact_context()` if `config.context.redact` is true and `--no-redact` not passed, before `format_context_message()`
- [x] T028 [US3] Write end-to-end test in `tests/integration/test_context_cli.py` — `hey debug context` with secret-containing history shows `[REDACTED]`, `hey debug context --no-redact` shows raw values. **Negative path**: verify item whose entire content is a secret is preserved with `[REDACTED]` (not dropped)

**Checkpoint**: Secrets are redacted by default in both `hey debug context` output and actual API calls. `--no-redact` bypasses redaction.

---

## Phase 6: User Story 4 — Manual Context Editing (Priority: P2)

**Goal**: Users can manually edit or filter context before sending — via `$EDITOR`, `--exclude` patterns, or `--no-context`.

**Independent Test**: Run `hey debug context --edit`, modify JSON in editor, verify changes are reflected. Run `hey --exclude "password" "explain"` and verify matching items removed.

### Tests for User Story 4

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T029 [P] [US4] Write tests for `apply_exclusions(items, patterns)` in `tests/unit/test_context.py` — cover: case-sensitive substring match on `content`, multiple patterns, all items excluded → empty list, no patterns → original list. Also cover `--exclude-file` parsing: skip empty lines, skip whitespace-only lines, file-not-found → `FileNotFoundError`
- [x] T030 [P] [US4] Write tests for `edit_context(items)` in `tests/unit/test_context.py` — cover: mock `subprocess.call` with `$EDITOR`, user deletes item → item removed, user saves empty `[]` → empty list, `$EDITOR` not set → falls back to `vi`, invalid JSON after edit → error with exit code 1
- [x] T031 [P] [US4] Write tests for `--no-context` flag in `tests/unit/test_main.py` — cover: prompt sent with zero context items (FR-019)

### Implementation for User Story 4

- [x] T032 [US4] Implement `apply_exclusions(items, patterns) → list[ContextItem]` in `src/hey_cli/context.py` — case-sensitive substring match on `content` field, remove matching items
- [x] T033 [US4] Implement `edit_context(items) → list[ContextItem]` in `src/hey_cli/context.py` — write pretty JSON to `tempfile.NamedTemporaryFile`, run `subprocess.call([$EDITOR, path])` (fallback `vi`), read back and parse JSON, delete temp file, raise on invalid JSON
- [x] T034 [US4] Implement `--exclude` and `--exclude-file` flag handling in `src/hey_cli/main.py` — extract patterns from repeated `--exclude` flags and from file lines (`--exclude-file`), call `apply_exclusions()` after redaction in prompt flow
- [x] T035 [US4] Implement `--edit` flag for `hey debug context --edit` in `src/hey_cli/main.py` — after collecting/redacting context, call `edit_context()`, display modified JSON
- [x] T036 [US4] Implement `--no-context` flag (FR-019) in `src/hey_cli/main.py` — when present, skip `collect_context()` entirely, send prompt with empty context list
- [x] T037 [US4] Write end-to-end test in `tests/integration/test_context_cli.py` — `--exclude` removes matching items, `--exclude` matching all items → empty context, `--no-context` produces empty context, `--edit` invokes editor (mocked). **Negative paths**: `--exclude-file nonexistent.txt` → stderr error + exit 1, `--edit` with user saving invalid JSON → stderr error + exit 1

**Checkpoint**: All context editing mechanisms work. `--exclude`, `--exclude-file`, `--edit`, and `--no-context` function correctly.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validation, quality gates, and cleanup across all stories

- [x] T038 Validate FR-017: run `hey debug context` and compare output structure to actual payload built in `_run_prompt()` — must be identical after redaction and exclusions
- [x] T039 Create performance benchmark in `tests/benchmark_context.py` — measure `collect_context()` + `redact_context()` pipeline wall time with 20 history items and basic redaction, assert < 100ms p95 over 100 iterations (NFR-001, constitution IV). Include benchmark for aggressive redaction level.
- [x] T040 Run full test suite (`pytest`), verify ≥80% coverage on all new/changed files (`context.py`, `redact.py`, `main.py`, `config.py`, `history.py`)
- [x] T041 Run `quickstart.md` validation: execute all example commands from quickstart and verify expected behavior
- [x] T042 Code cleanup: `ruff check src/hey_cli/`, verify no function exceeds 50 lines, remove dead code and unused imports

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational — MVP delivery target
- **US2 (Phase 4)**: Depends on Foundational — can run parallel with US1
- **US3 (Phase 5)**: Depends on Foundational — can run parallel with US1/US2
- **US4 (Phase 6)**: Depends on Foundational — can run parallel with US1/US2/US3
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (Debug Context)**: Foundation only — no cross-story deps
- **US2 (Config)**: Foundation only — config affects collection but US1 works with defaults
- **US3 (Redaction)**: Foundation only — redaction is additive to the pipeline
- **US4 (Manual Editing)**: Foundation only — editing/exclusion is additive to the pipeline

### Within Each User Story (TDD Order)

1. Write tests → confirm they FAIL (Red)
2. Implement minimal code to pass tests (Green)
3. Refactor to quality standard (Refactor)
4. Write integration test to verify end-to-end

### Parallel Opportunities

**Phase 2 (Foundational)**:
- T004 ∥ T005 (different test files)
- T006 ∥ T007 (different source files, after respective tests pass)

**Phase 3–6 (User Stories)**:
- All four user stories can run in parallel after Phase 2 completes
- Within each story: test tasks marked [P] can run in parallel

**Within US3**:
- T020 ∥ T021 ∥ T022 (three independent test files/sections)

**Within US4**:
- T029 ∥ T030 ∥ T031 (three independent test areas)

---

## Parallel Example: User Story 3

```bash
# Launch all US3 tests in parallel (Red phase):
Task: T020 "Basic redaction pattern tests in tests/unit/test_redact.py"
Task: T021 "Aggressive redaction pattern tests in tests/unit/test_redact.py"
Task: T022 "redact_context() tests in tests/unit/test_redact.py"

# Then implement sequentially (Green phase):
Task: T023 "Basic patterns in src/hey_cli/redact.py"
Task: T024 "Aggressive patterns in src/hey_cli/redact.py"
Task: T025 "redact_context() in src/hey_cli/redact.py"
Task: T026 "Wire --no-redact flag"
Task: T027 "Integrate into prompt flow"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 (Debug Context Inspection)
4. **STOP and VALIDATE**: `hey debug context` outputs correct JSON
5. Deploy/demo — users can now inspect context

### Incremental Delivery

1. Setup + Foundational → Pipeline ready
2. Add US1 → Debug context works → **MVP**
3. Add US2 → Config works → Users can tune context
4. Add US3 → Redaction works → Secrets protected by default
5. Add US4 → Manual editing works → Full control
6. Polish → Quality gates pass → Ready for merge

### Recommended Single-Developer Order

1. Phase 1 → Phase 2 → Phase 3 (MVP checkpoint)
2. Phase 5 (Redaction — security is high value)
3. Phase 4 (Config — refines existing behavior)
4. Phase 6 (Manual editing — P2 priority)
5. Phase 7 (Polish)

---

## Summary

| Phase | Story | Task Count | Key Files |
|-------|-------|-----------|-----------|
| 1. Setup | — | 3 | context.py, redact.py stubs |
| 2. Foundational | — | 5 | history.py, context.py, main.py |
| 3. US1 Debug | P1 | 5 | main.py, test_main.py, test_context_cli.py |
| 4. US2 Config | P1 | 6 | config.py, context.py, main.py |
| 5. US3 Redact | P1 | 9 | redact.py, main.py, test_redact.py |
| 6. US4 Edit | P2 | 9 | context.py, main.py, test_context.py |
| 7. Polish | — | 5 | All files |
| **Total** | | **42** | |

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- TDD: Write tests first, verify they fail, then implement
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently

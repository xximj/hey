# Tasks: hey — Terminal AI Helper CLI

**Input**: Design documents from `/specs/001-hey-terminal-cli/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Included per Constitution Principle II (Testing Standards — TDD mandatory).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- Package: `src/hey_cli/`
- Tests: `tests/unit/`, `tests/integration/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and directory structure

- [ ] T001 Create directory structure: `src/hey_cli/`, `tests/unit/`, `tests/integration/` per plan.md
- [ ] T002 Create `pyproject.toml` with project metadata, `openai>=2.0.0` dependency, `pytest`/`pytest-cov` dev dependencies, and `hey = "hey_cli.main:main"` entry point
- [ ] T003 [P] Create `src/hey_cli/__init__.py` and `tests/__init__.py` package init files

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core modules that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

### Tests (write FIRST, ensure they FAIL)

- [ ] T004 [P] Write unit tests for config load/save in `tests/unit/test_config.py`: test loading existing config, loading missing file, loading corrupt JSON, saving config creates directory and file
- [ ] T005 [P] Write unit tests for spinner in `tests/unit/test_spinner.py`: test start/stop lifecycle, verify output goes to stderr only, verify spinner clears line on stop
- [ ] T006 [P] Write unit tests for API wrapper in `tests/unit/test_api.py`: test successful completion call with mocked OpenAI client, test extracting answer from response, test empty response handling

### Implementation

- [ ] T007 Implement `load_config()` and `save_config()` functions in `src/hey_cli/config.py`: read/write `~/.config/hey/config.json` using stdlib `json`, create directory with `os.makedirs`, handle `FileNotFoundError` and `JSONDecodeError` (pass T004 tests)
- [ ] T008 [P] Implement `Spinner` class in `src/hey_cli/spinner.py`: threaded daemon with braille characters on `sys.stderr`, `start()`/`stop()` methods, `threading.Event` for signaling, clear line on stop (pass T005 tests)
- [ ] T009 [P] Implement `ask()` function in `src/hey_cli/api.py`: accept config dict and messages list, lazy `from openai import OpenAI`, call `client.chat.completions.create()`, return `completion.choices[0].message.content`, handle empty response (pass T006 tests)
- [ ] T010 Create `main()` entry point in `src/hey_cli/main.py`: parse `sys.argv`, show usage message if no args, route `set config` to config flow, route everything else to prompt flow (stub prompt flow for now)

**Checkpoint**: Foundation ready — all modules importable, tests pass, `hey` command resolves but prompt flow is stubbed

---

## Phase 3: User Story 1 — Ask a Question via Prompt (Priority: P1) MVP

**Goal**: User runs `hey <prompt>` and gets an AI answer with a loading spinner

**Independent Test**: Run `hey what is 2+2` with a valid API key and verify the answer is printed to stdout with no extra output

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T011 [P] [US1] Write integration test for core prompt flow in `tests/integration/test_cli.py`: mock OpenAI client, invoke `main()` with args, assert only answer text on stdout, assert spinner appeared on stderr, assert exit code 0
- [ ] T012 [P] [US1] Write test for missing config error in `tests/integration/test_cli.py`: invoke `main()` with no config file, assert stderr contains "hey set config", assert exit code 1

### Implementation for User Story 1

- [ ] T013 [US1] Wire prompt flow in `src/hey_cli/main.py`: load config, validate API key exists, start spinner, build messages list (system prompt + user prompt), call `api.ask()`, stop spinner, print answer to stdout
- [ ] T014 [US1] Add missing-config error path in `src/hey_cli/main.py`: if no config or no `api_key`, print "Error: No API key configured. Run \"hey set config\" to set up." to stderr, exit 1 (FR-010)
- [ ] T015 [US1] Add API and network error handling in `src/hey_cli/main.py`: catch `openai.AuthenticationError` → "Invalid API key" message, catch connection errors → "Could not reach OpenAI API" message, catch generic API errors → human-readable stderr message (FR-011)

**Checkpoint**: `hey <prompt>` works end-to-end with valid config. Errors handled. MVP functional.

---

## Phase 4: User Story 2 — Pipe Input as Context (Priority: P1)

**Goal**: User pipes command output into `hey` and the piped content is used as context instead of shell history

**Independent Test**: Run `echo "hello world" | hey what does this say` and verify the response references the piped content

### Tests for User Story 2

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T016 [P] [US2] Write test for stdin detection and piped input in `tests/unit/test_main.py`: mock `sys.stdin.isatty()` returning `False`, mock `sys.stdin.read()`, verify piped content is included in messages sent to API
- [ ] T017 [P] [US2] Write test for empty stdin fallback in `tests/unit/test_main.py`: mock `sys.stdin.isatty()` returning `False` with empty string, verify graceful fallback (no crash, proceeds without context)

### Implementation for User Story 2

- [ ] T018 [US2] Add stdin detection in `src/hey_cli/main.py`: check `sys.stdin.isatty()`, if `False` read `sys.stdin.read()` as terminal context, prepend to user message with "Recent terminal context:\n" delimiter per contracts/cli-interface.md
- [ ] T019 [US2] Handle empty piped stdin in `src/hey_cli/main.py`: if piped stdin is empty or whitespace-only, proceed without context (do not crash)

**Checkpoint**: `cat file | hey explain this` works. Empty pipes handled gracefully.

---

## Phase 5: User Story 3 — Configure API Settings (Priority: P2)

**Goal**: User runs `hey set config` to interactively set API key and model

**Independent Test**: Run `hey set config`, enter test values, verify `~/.config/hey/config.json` contains the entered values

### Tests for User Story 3

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T020 [P] [US3] Write tests for interactive config in `tests/unit/test_config.py`: mock `input()` calls, test new config creation (no existing file), test updating existing config (shows current values), test config file written with correct JSON structure

### Implementation for User Story 3

- [ ] T021 [US3] Implement `run_config()` interactive flow in `src/hey_cli/config.py`: prompt for API key (show masked current value if exists), prompt for model (show current value, default `gpt-4o`), save to `~/.config/hey/config.json`, print confirmation to stderr (FR-007, FR-008)
- [ ] T022 [US3] Wire `set config` routing in `src/hey_cli/main.py`: detect `args[0] == "set"` and `args[1] == "config"`, call `run_config()`, ignore extra arguments

**Checkpoint**: `hey set config` creates/updates config file interactively. Config persists across sessions.

---

## Phase 6: User Story 4 — Automatic Shell History Context (Priority: P2)

**Goal**: When no stdin is piped, the CLI reads recent shell history as context for the prompt

**Independent Test**: Run several commands, then run `hey what did I just do` and verify the answer references recent commands

### Tests for User Story 4

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T023 [P] [US4] Write tests for shell detection in `tests/unit/test_history.py`: mock `$SHELL` env var, test zsh detection returns `~/.zsh_history`, test bash detection returns `~/.bash_history`, test unknown shell returns `None`
- [ ] T024 [P] [US4] Write tests for tail reading in `tests/unit/test_history.py`: create temp file with 100 lines, verify only last 50 returned, test empty file returns empty list, test missing file returns empty list, test zsh timestamp prefix stripping

### Implementation for User Story 4

- [ ] T025 [US4] Implement `get_history_path()` in `src/hey_cli/history.py`: detect shell from `$SHELL` env var, return appropriate history file path or `None`
- [ ] T026 [US4] Implement `read_last_n_lines(filepath, n=50)` in `src/hey_cli/history.py`: binary backward-seek from end of file, read last `n` lines efficiently, strip zsh timestamp prefixes (`: 1234567890:0;`), handle `FileNotFoundError`/`PermissionError` gracefully
- [ ] T027 [US4] Integrate history context into prompt flow in `src/hey_cli/main.py`: when `sys.stdin.isatty()` is `True`, call `get_history_path()` then `read_last_n_lines()`, prepend history as "Recent terminal context:\n" in user message

**Checkpoint**: All user stories functional. `hey` enriches prompts with shell history when no pipe is present.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final validation, edge cases, and quality assurance

- [ ] T028 [P] Verify all error messages match `contracts/cli-interface.md` error table in `src/hey_cli/main.py`
- [ ] T029 [P] Verify lazy import architecture: confirm `import openai` occurs only inside prompt flow (after spinner starts), not at module level in `src/hey_cli/main.py` and `src/hey_cli/api.py`
- [ ] T030 Run `pytest --cov=hey_cli --cov-fail-under=80` and verify coverage >= 80% across all modules
- [ ] T031 Run quickstart.md validation: `pip install .`, `hey set config`, `hey what is 2+2`, verify end-to-end flow

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - US1 (Phase 3) has no dependencies on other stories
  - US2 (Phase 4) builds on US1's prompt flow (must complete after US1)
  - US3 (Phase 5) can run in parallel with US1/US2 (independent config flow)
  - US4 (Phase 6) can run in parallel with US2/US3 (independent history module), but integrates into main.py after US2
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) — No dependencies on other stories
- **User Story 2 (P1)**: Depends on US1 completion (extends the prompt flow in main.py)
- **User Story 3 (P2)**: Can start after Foundational (Phase 2) — Independent of US1/US2
- **User Story 4 (P2)**: Can start after Foundational (Phase 2) — Independent module, but main.py integration after US2

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Module functions before main.py wiring
- Core path before error handling
- Story complete before moving to next priority

### Parallel Opportunities

- **Phase 1**: T003 can run parallel with T001/T002
- **Phase 2**: T004, T005, T006 (all tests) can run in parallel; T008, T009 can run in parallel after their tests pass
- **Phase 3**: T011 and T012 can run in parallel
- **Phase 4**: T016 and T017 can run in parallel
- **Phase 5**: T020 can run in parallel with Phase 4 tasks (different files)
- **Phase 6**: T023 and T024 can run in parallel
- **Phase 7**: T028, T029 can run in parallel

---

## Parallel Example: Foundational Phase

```bash
# Launch all foundational tests in parallel (different files):
Task: "Write unit tests for config load/save in tests/unit/test_config.py"
Task: "Write unit tests for spinner in tests/unit/test_spinner.py"
Task: "Write unit tests for API wrapper in tests/unit/test_api.py"

# After tests written, launch independent implementations in parallel:
Task: "Implement Spinner class in src/hey_cli/spinner.py"
Task: "Implement ask() function in src/hey_cli/api.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `hey <prompt>` works end-to-end with config and error handling
5. Install and demo if ready

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. User Story 1 → test independently → MVP!
3. User Story 2 → pipe support added → test independently
4. User Story 3 → interactive config → test independently
5. User Story 4 → shell history context → test independently
6. Polish → coverage, error messages, quickstart validation

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing (Red-Green-Refactor)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Lazy imports are critical for performance (SC-002) — verify in T029

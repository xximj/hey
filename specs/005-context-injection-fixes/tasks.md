# Tasks: Context Injection Fixes

**Input**: Design documents from `/specs/005-context-injection-fixes/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Included — constitution mandates TDD (Red-Green-Refactor).

**Organization**: Tasks grouped by user story. US1 is fully independent. US2+US3 share shell hook infrastructure (foundational). US4+US5 build on US2. US6 is independent.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1–US6)
- Exact file paths included

---

## Phase 1: Foundational (Blocking Prerequisites)

**Purpose**: Create shared modules used by multiple user stories. Must complete before any story work.

**⚠️ CRITICAL**: US2, US3, US4, and US5 all depend on these modules.

- [X] T001 [P] Write failing tests for short timestamp formatting in tests/unit/test_timestamp.py — test short_ts() with known epochs, None input, format pattern validation per data-model.md
- [X] T002 [P] Write failing tests for shell hook generation in tests/unit/test_init_cmd.py — test zsh hook output, bash hook output, idempotent install (marker detection), shell detection from $SHELL, sessions dir creation
- [X] T003 Implement timestamp.short_ts() in src/hey_cli/timestamp.py — strftime("%y-%m-%d-%H:%M:%S") with local time, accept epoch or None per contracts/internal-api.md §2
- [X] T004 Implement init_cmd.run_init() in src/hey_cli/init_cmd.py — detect shell, generate zsh (add-zsh-hook preexec/precmd + fd redirection + JSONL write) and bash (PROMPT_COMMAND + trap DEBUG + hardcoded fds) hooks, write between `# >>> hey init >>>`/`# <<< hey init <<<` markers, create ~/.config/hey/sessions/ dir per research.md R2+R6
- [X] T005 Add `hey init` command routing in src/hey_cli/main.py — handle args[0]=="init", import and call run_init()

**Checkpoint**: timestamp.py and init_cmd.py pass all tests. `hey init` installs shell hook.

---

## Phase 2: User Story 1 — Piped Command + Output Injection (P1) 🎯 MVP

**Goal**: When stdin is piped, inject both the originating command (detected via process tree) and the piped output into the AI context.

**Independent Test**: Run `sleep 5 | hey "test"` and verify context contains `sleep 5` as the command plus any piped output.

### Tests for US1 ⚠️

> **Write tests FIRST, ensure they FAIL before implementation**

- [X] T006 [P] [US1] Write failing tests for pipeline detection in tests/unit/test_pipeline.py — test get_pipeline_command() returns None when not piped, test PGID-based ps call on macOS and Linux, test fallback to universal ps, test short-lived process returns None, test subprocess timeout handling
- [X] T007 [P] [US1] Write failing tests for piped context in tests/unit/test_context.py — test collect_context with stdin_data includes detected command in context item, test format_context_message for stdin items includes command label and output, test empty piped input still includes command

### Implementation for US1

- [X] T008 [US1] Implement get_pipeline_command() in src/hey_cli/pipeline.py — detect piped stdin via stat.S_ISFIFO, query ps by PGID (macOS: -g, Linux: --pgrp), fallback to ps -eo pid,pgid,args, return sibling args with highest PID < own PID, 2s timeout per contracts/internal-api.md §1
- [X] T009 [US1] Update collect_context() in src/hey_cli/context.py — when use_stdin is True and stdin_data is not None, call pipeline.get_pipeline_command() to get originating command, include it as "command" field in context item, use short_ts() for timestamp
- [X] T010 [US1] Update format_context_message() in src/hey_cli/context.py — for stdin-type items, format as `[stdin] (timestamp) command: <cmd>\n<output>` per contracts/internal-api.md §7

**Checkpoint**: `cat /etc/hosts | hey debug context` shows both the command `cat /etc/hosts` and the file contents.

---

## Phase 3: User Story 2 — Rich History Entries (P1)

**Goal**: History entries include command, stdout, stderr, exit code, and timestamp. Read from session JSONL files instead of shell history.

**Independent Test**: Run commands in a shell with `hey init` hook active, then run `hey debug context` and verify entries contain stdout/stderr.

**Depends on**: Phase 1 (init_cmd.py, timestamp.py)

### Tests for US2 ⚠️

- [X] T011 [P] [US2] Write failing tests for JSONL session reading in tests/unit/test_history.py — test read_session() with valid JSONL file returns entries in reverse order, test limit parameter, test missing file returns empty list, test malformed lines are skipped, test get_active_session_id() reads HEY_SESSION_ID env var, test returns None when env var unset
- [X] T012 [P] [US2] Write failing tests for history context formatting in tests/unit/test_context.py — test collect_context in history mode reads session JSONL, test format_context_message for history items includes cmd/stdout/stderr/exit code, test items without stdout/stderr omit those fields, test history_limit config is respected

### Implementation for US2

- [X] T013 [US2] Rewrite src/hey_cli/history.py — implement read_session(session_id, limit) to read ~/.config/hey/sessions/<session_id>.jsonl, parse JSONL with json.loads per line, skip JSONDecodeError, return last `limit` entries in reverse order; implement get_active_session_id() reading HEY_SESSION_ID env var per contracts/internal-api.md §3+§4
- [X] T014 [US2] Update collect_context() in src/hey_cli/context.py — when use_history is True, call history.get_active_session_id() then history.read_session(), build context items with type="history", command=entry["cmd"], content=formatted string with stdout/stderr, time=entry["ts"], exit_code=entry["exit"] per contracts/internal-api.md §6
- [X] T015 [US2] Update format_context_message() in src/hey_cli/context.py — for history-type items, format as `[history] (timestamp) cmd → exit N\nstdout: ...\nstderr: ...` per contracts/internal-api.md §7
- [X] T016 [US2] Update redact_context() in src/hey_cli/redact.py — apply redaction to stdout and stderr fields within context item content, not just the command string per FR-013

**Checkpoint**: With hook active, `hey debug context` shows rich entries with stdout/stderr from recent commands.

---

## Phase 4: User Story 3 — Session-Scoped History (P1)

**Goal**: Each terminal session has isolated history via UUID-named JSONL files. Old session files are cleaned up automatically.

**Independent Test**: Open two terminal tabs, run different commands in each, verify `hey debug context` in each tab shows only that tab's commands.

**Depends on**: Phase 1 (init_cmd.py), Phase 3 (history.py)

### Tests for US3 ⚠️

- [X] T017 [P] [US3] Write failing tests for session cleanup in tests/unit/test_init_cmd.py — test cleanup_old_sessions() removes files older than 24h, test keeps files newer than 24h, test handles empty sessions dir, test handles missing sessions dir
- [X] T018 [P] [US3] Write failing tests for session isolation in tests/unit/test_history.py — test read_session with different session IDs returns different entries, test read_session only reads specified session file

### Implementation for US3

- [X] T019 [US3] Add cleanup_old_sessions() to src/hey_cli/init_cmd.py — scan ~/.config/hey/sessions/, delete .jsonl files with mtime > 24h, called during hook initialization per research.md R3 cleanup strategy
- [X] T020 [US3] Update shell hook in src/hey_cli/init_cmd.py — add cleanup call to the hook's initialization block (runs once per session start), ensure HEY_SESSION_ID is exported so hey CLI can read it
- [X] T021 [US3] Integration test for session isolation in tests/integration/test_context_cli.py — create two session files with different UUIDs and entries, set HEY_SESSION_ID to one, verify collect_context only returns that session's entries

**Checkpoint**: Two concurrent sessions show completely independent context. Old session files auto-cleaned.

---

## Phase 5: User Story 4 — Short Time Format (P2)

**Goal**: All timestamps use `YY-MM-DD-HH:MM:SS` format. Zero instances of old ISO-8601 format remain.

**Independent Test**: Run `hey debug context` and verify all timestamps match the short pattern.

**Depends on**: Phase 1 (timestamp.py), Phase 3 (history.py rewrite)

- [X] T022 [US4] Remove _epoch_to_iso() and all ISO-8601 timestamp references from src/hey_cli/history.py — function is dead code after rewrite, remove import of datetime/timezone if unused
- [X] T023 [US4] Verify stdin timestamp in src/hey_cli/context.py uses timestamp.short_ts() — update the datetime.now(timezone.utc).isoformat() call in the stdin path to use short_ts() instead
- [X] T024 [US4] Update all timestamp assertions in tests/unit/test_history.py and tests/unit/test_context.py — replace ISO-8601 expected values with short format, add regex validation for YY-MM-DD-HH:MM:SS pattern

**Checkpoint**: `grep -r "isoformat\|ISO" src/hey_cli/` returns zero matches. All tests pass with short timestamps.

---

## Phase 6: User Story 5 — History as Context Source for Non-Piped Requests (P2)

**Goal**: Every non-piped `hey` invocation includes session history context in the API request.

**Independent Test**: Run `hey "question"` without piping and verify the user message sent to the API includes history entries.

**Depends on**: Phase 3 (history reading), Phase 5 (timestamps)

- [X] T025 [US5] Verify _collect_and_process_context() in src/hey_cli/main.py correctly collects history when stdin_data is None — ensure the auto mode path calls collect_context which reads session JSONL, add error message "Run `hey init` to set up shell integration" when HEY_SESSION_ID is unset and mode is auto/history
- [X] T026 [US5] Write integration test for non-piped context flow in tests/integration/test_context_cli.py — mock a session JSONL file, set HEY_SESSION_ID, invoke _run_prompt flow, assert user message contains history context entries

**Checkpoint**: `hey debug context` (without piping) shows session history entries. Error message shown if hook not installed.

---

## Phase 7: User Story 6 — Rename Config Subcommand (P3)

**Goal**: `hey config api` replaces `hey set config`. `hey config` shows available subcommands.

**Independent Test**: Run `hey config api` — interactive flow starts. Run `hey set config` — error shown. Run `hey config` — lists subcommands.

**Independent from all other stories.**

### Tests for US6 ⚠️

- [X] T027 [P] [US6] Write failing tests for new command routing in tests/unit/test_main.py — test "config api" routes to run_config, test "set config" prints error to stderr with exit 1, test "config" alone prints subcommand list, test "config context" still works
- [X] T028 [P] [US6] Write failing tests for config api in tests/unit/test_config.py — verify run_config is callable from new routing path (same behavior validation as existing tests)

### Implementation for US6

- [X] T029 [US6] Update command routing in src/hey_cli/main.py — replace `args[0]=="set" and args[1]=="config"` with `args[0]=="config" and args[1]=="api"`, add `args[0]=="config" and len(args)==1` handler that prints "Available subcommands: api, context", add `args[0]=="set"` handler that prints error "Unknown command. Did you mean 'hey config api'?" per contracts/internal-api.md §8
- [X] T030 [US6] Update error message in _run_prompt() in src/hey_cli/main.py — change "Run `hey set config`" to "Run `hey config api`" in the missing API key error message

**Checkpoint**: `hey config api` works. `hey set config` shows error. `hey config` lists subcommands.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Integration tests, redaction coverage, benchmarks, final validation.

- [X] T031 Update tests/unit/test_redact.py — add test cases for redacting stdout/stderr content (API keys in error output, config values in command output)
- [X] T032 Update tests/integration/test_cli.py — end-to-end tests for `hey init` (hook installs), `hey config api` (interactive flow), `hey config` (subcommand list)
- [X] T033 Update tests/integration/test_context_cli.py — end-to-end test for piped context with command detection, end-to-end test for session history context
- [X] T034 Update tests/benchmark_context.py — benchmark new context pipeline: session JSONL reading, format_context_message with stdout/stderr, pipeline detection latency
- [X] T035 Run full test suite and lint: `pytest --cov=hey_cli tests/ && ruff check src/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Foundational)**: No dependencies — start immediately
- **Phase 2 (US1)**: No dependency on Phase 1 — can run in parallel with Foundational
- **Phase 3 (US2)**: Depends on Phase 1 (timestamp.py, init_cmd.py)
- **Phase 4 (US3)**: Depends on Phase 3 (history.py rewrite)
- **Phase 5 (US4)**: Depends on Phase 3 (history.py rewrite)
- **Phase 6 (US5)**: Depends on Phase 3 (history reading)
- **Phase 7 (US6)**: No dependencies — can run in parallel with anything
- **Phase 8 (Polish)**: Depends on all story phases complete

### User Story Dependencies

```
Phase 1 (Foundational) ──┬──> Phase 3 (US2) ──┬──> Phase 4 (US3)
                         │                    ├──> Phase 5 (US4)
                         │                    └──> Phase 6 (US5)
                         │
Phase 2 (US1) ──────────(independent, parallel with all)
Phase 7 (US6) ──────────(independent, parallel with all)
                         │
                         └──> Phase 8 (Polish) ── after all stories
```

### Within Each User Story

- Tests MUST be written and FAIL before implementation (TDD)
- history.py before context.py (data source before consumer)
- context.py before main.py (module before caller)
- Unit tests before integration tests

### Parallel Opportunities

- T001 + T002 can run in parallel (different test files)
- T006 + T007 can run in parallel (different test files)
- T011 + T012 can run in parallel (different test files)
- T017 + T018 can run in parallel (different test files)
- T027 + T028 can run in parallel (different test files)
- Phase 2 (US1) can run in parallel with Phase 1 (Foundational)
- Phase 7 (US6) can run in parallel with any other phase

---

## Parallel Example: US1

```bash
# Launch US1 tests in parallel (they touch different files):
Task: "Write pipeline detection tests in tests/unit/test_pipeline.py"
Task: "Write piped context tests in tests/unit/test_context.py"

# Then implement sequentially:
Task: "Implement pipeline.py"        # standalone module
Task: "Update context.py stdin path" # depends on pipeline.py
Task: "Update context formatting"    # depends on context.py changes
```

---

## Implementation Strategy

### MVP First (US1 Only — Piped Command Detection)

1. Complete Phase 1: Foundational (timestamp.py, init_cmd.py)
2. Complete Phase 2: US1 (pipeline.py, context.py stdin path)
3. **STOP and VALIDATE**: `cat /etc/hosts | hey debug context` shows command + output
4. This alone delivers the single most impactful improvement

### Incremental Delivery

1. Phase 1 (Foundational) → shell hook + timestamps ready
2. Phase 2 (US1) → piped commands include originating command ✅
3. Phase 3 (US2) → history entries include stdout/stderr ✅
4. Phase 4 (US3) → sessions are isolated per terminal tab ✅
5. Phase 5 (US4) → all timestamps short format ✅
6. Phase 6 (US5) → non-piped requests always include history ✅
7. Phase 7 (US6) → config command renamed ✅
8. Phase 8 (Polish) → integration tests, benchmarks, cleanup

### Fastest Path (2 parallel tracks)

```
Track A: US1 (pipeline) → US6 (config rename) → Polish
Track B: Foundational → US2 (history) → US3 (sessions) → US4 (timestamps) → US5 (non-piped) → Polish
```

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story
- TDD enforced: test tasks come before implementation tasks in each phase
- Commit after each completed phase
- Stop at any checkpoint to validate story independently
- Shell hook code (init_cmd.py) generates shell script strings — test by comparing output, not by executing
- Pipeline detection (pipeline.py) requires mocking subprocess.run in tests
- Session isolation tests use temp directories and HEY_SESSION_ID env var

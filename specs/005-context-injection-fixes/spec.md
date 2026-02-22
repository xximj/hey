# Feature Specification: Context Injection Fixes

**Feature Branch**: `005-context-injection-fixes`
**Created**: 2026-02-22
**Status**: Draft
**Input**: User description: "Context control improvements — fix piped command injection, history JSON structure, time format, history as API context source, rename config subcommand"

## Clarifications

### Session 2026-02-22

- Q: How should stdout/stderr be captured for history entries? → A: Shell hook installed via `hey init` that logs all command output to a hey-managed history file (`~/.config/hey/history.json`) automatically.
- Q: How should the originating command be detected for piped input? → A: Process tree inspection via `ps` — detect sibling pipeline process automatically with no user action. Falls back to "piped input" if detection fails.
- Q: What truncation limit should apply to stdout/stderr in history entries? → A: 50 lines per stream (stdout and stderr each capped at 50 lines, keeping the tail/most recent lines).
- Q: Should the existing redaction system apply to captured stdout/stderr? → A: Yes, apply existing redaction to stdout/stderr at context injection time (before API call), same pipeline as command strings.
- Q: Should history persist across terminal sessions? → A: No. History is session-scoped — when a new terminal session starts, the history file is flushed. When the terminal closes, context from that session is gone.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Piped Command + Output Injection (Priority: P1)

A user runs a command and pipes its output to `hey` (e.g., `ls -la | hey "explain this"`). The AI should receive **both** the command that was run and its output, so it can give a contextually rich answer. Currently, only the piped output is injected — the command itself is missing, which forces the AI to guess what produced the output.

**Why this priority**: Without the originating command, the AI lacks critical context. A list of files could come from `ls`, `find`, `du`, etc. — each implies a different user intent. This is the single most impactful fix for response quality.

**Independent Test**: Can be fully tested by piping any command to `hey` and verifying the AI prompt contains both the command string and its output.

**Acceptance Scenarios**:

1. **Given** a user runs `ls -la | hey "what are these files?"`, **When** the prompt is built, **Then** the context sent to the AI includes the command `ls -la` and the full output of that command.
2. **Given** a user runs `cat /etc/hosts | hey "explain"`, **When** the prompt is built, **Then** the context includes `cat /etc/hosts` as the originating command and the file contents as the output.
3. **Given** a user pipes an empty result (e.g., `echo "" | hey "why empty?"`), **When** the prompt is built, **Then** the context includes the command `echo ""` and indicates the output was empty.

---

### User Story 2 - Rich History Entries (Priority: P1)

A user relies on `hey` for non-piped questions (e.g., `hey "why did my last deploy fail?"`). The system should inject recent terminal history entries that include the command, its stdout, stderr, and a short timestamp — all in descending order (newest first). Currently, history entries only store the command string without any output, making the context shallow and unhelpful. A shell hook (installed via `hey init`) captures command output automatically and writes entries to a hey-managed history file (`~/.config/hey/history.json`). History is session-scoped: when a user opens a new terminal, the history file is flushed and starts fresh. This ensures context stays relevant to the current work session and does not accumulate stale data from past sessions.

**Why this priority**: History is the primary context source for non-piped queries. Without stdout/stderr, the AI has no visibility into what actually happened — it only sees what the user typed, not the results.

**Independent Test**: Can be fully tested by running several commands, then asking `hey` a question without piping, and verifying the injected context contains command, stdout, stderr, and timestamp for each recent entry, ordered newest-first.

**Acceptance Scenarios**:

1. **Given** a user has run several commands recently, **When** they invoke `hey "what happened?"` without piping, **Then** the context sent to the AI contains each command along with its stdout, stderr, and timestamp, ordered from most recent to oldest.
2. **Given** a command produced stderr output (e.g., a failed `pip install`), **When** that entry is included in context, **Then** the stderr content is present and distinguishable from stdout.
3. **Given** a command produced no output, **When** that entry is included in context, **Then** the entry still appears with the command and timestamp, with output fields empty or absent.

---

### User Story 3 - Session-Scoped History (Priority: P1)

The history captured by the shell hook should only contain entries from the current terminal session. When a user opens a new terminal window or tab, the history file is flushed and recording starts fresh. When the terminal is closed, the history from that session is gone. This prevents stale context from old sessions polluting the AI's understanding of the user's current work.

**Why this priority**: Without session scoping, the history file grows indefinitely and fills with irrelevant commands from hours or days ago. The AI would receive noisy, outdated context that degrades response quality. Session scoping ensures the AI only sees what the user has been doing in this sitting.

**Independent Test**: Can be tested by opening a terminal, running commands, verifying they appear in history context, then closing and reopening the terminal and confirming the old entries are gone and the history file is empty/reset.

**Acceptance Scenarios**:

1. **Given** a user opens a new terminal session, **When** the shell hook initializes, **Then** the history file is flushed (cleared) and starts empty for this session.
2. **Given** a user has run commands in the current session, **When** they ask `hey` a question, **Then** only commands from this session appear in the context.
3. **Given** a user closes their terminal and opens a new one, **When** they ask `hey` a question without running prior commands, **Then** no history context is included (history is empty).
4. **Given** a user has multiple terminal tabs/windows open, **When** they ask `hey` in one tab, **Then** context only includes history from that specific session, not from other tabs.

---

### User Story 4 - Short Time Format (Priority: P2)

Timestamps displayed in context entries and stored in history should use a compact format like `26-02-22-15:56:48` instead of the verbose ISO-8601 `2026-02-22T15:56:48+00:00`. This reduces visual noise and saves token space when sending context to the AI.

**Why this priority**: Cosmetic but practical — shorter timestamps reduce token usage and improve readability in debug output and context messages. Lower priority because it doesn't change what information is available.

**Independent Test**: Can be tested by checking that any timestamp produced by the system matches the short format pattern `YY-MM-DD-HH:MM:SS`.

**Acceptance Scenarios**:

1. **Given** a history entry with epoch timestamp `1740236208`, **When** it is formatted, **Then** the resulting timestamp is `25-02-22-17:56:48` (short format, no timezone suffix, no `T` separator).
2. **Given** a piped context entry is created, **When** its timestamp is recorded, **Then** it uses the same short format.
3. **Given** history entries are displayed via debug/inspect, **When** timestamps are shown, **Then** they all use the short format.

---

### User Story 5 - History as Context Source for Every Non-Piped Request (Priority: P2)

When a user runs `hey` without piping, the system must always send recent history entries as context alongside the user's question to the AI. This should work reliably on every request — the history context should be collected, formatted, and included in the API call.

**Why this priority**: This is foundational behavior. The existing code appears to handle this in auto mode, but this story ensures it is verified, reliable, and well-tested end-to-end.

**Independent Test**: Can be tested by running `hey "question"` without piping and verifying that the API request payload includes formatted history context.

**Acceptance Scenarios**:

1. **Given** a user runs `hey "what did I do?"` without piping, **When** the system prepares the API call, **Then** the user message includes recent history entries as context.
2. **Given** the user has context mode set to "auto", **When** they run `hey` without piping, **Then** history is used as the context source.
3. **Given** the user has context mode set to "history", **When** they run `hey` with or without piping, **Then** history is always used as the context source.

---

### User Story 6 - Rename Config Subcommand (Priority: P3)

The command `hey set config` should be renamed to `hey config api` for consistency with the existing `hey config context` subcommand. Both config commands should live under the `hey config` namespace.

**Why this priority**: This is a naming/UX consistency fix. It doesn't affect functionality, but improves discoverability and aligns the command structure.

**Independent Test**: Can be tested by running `hey config api` and verifying it launches the API key/model configuration flow, and that `hey set config` no longer works (or shows a deprecation message).

**Acceptance Scenarios**:

1. **Given** a user runs `hey config api`, **When** the command is processed, **Then** the interactive API key and model configuration flow starts.
2. **Given** a user runs `hey set config`, **When** the command is processed, **Then** the system either rejects it with an error or shows a message directing the user to `hey config api`.
3. **Given** a user runs `hey config` with no subcommand, **When** the command is processed, **Then** the system shows available config subcommands (`api`, `context`).

---

### Edge Cases

- What happens when the piped command cannot be detected (e.g., complex pipelines like `cmd1 | cmd2 | hey`)? The system should capture the immediately preceding command in the pipeline as best it can.
- What happens when history file is empty or missing? The system should gracefully send the question without context.
- What happens when a history entry has extremely large stdout/stderr? The system should truncate to a reasonable limit to avoid exceeding token limits.
- What happens when shell history format is unrecognized? The system should skip those entries and proceed with what it can parse.
- What happens when a user has multiple terminal tabs open? Each tab has its own session-scoped history; `hey` in one tab only sees that tab's commands.
- What happens if the terminal crashes (ungraceful exit)? The session's history file may remain on disk; it gets overwritten when a new session starts in that slot.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When input is piped, the system MUST inject both the originating command and the piped output into the AI context.
- **FR-002**: History entries MUST include the command, its stdout, its stderr, and a timestamp.
- **FR-003**: History entries MUST be ordered in descending chronological order (newest first) when injected as context.
- **FR-004**: All timestamps MUST use the short format `YY-MM-DD-HH:MM:SS` (e.g., `26-02-22-15:56:48`).
- **FR-005**: For non-piped invocations, the system MUST collect history entries and include them as context in every AI API request.
- **FR-006**: The `hey set config` command MUST be replaced by `hey config api`.
- **FR-007**: `hey config api` MUST provide the same interactive configuration flow as the current `hey set config` (API key and model selection).
- **FR-008**: `hey config` with no subcommand MUST display available subcommands.
- **FR-009**: Large stdout/stderr in history entries MUST be truncated to the last 50 lines per stream (stdout and stderr each capped independently) to prevent excessive token usage.
- **FR-010**: The system MUST gracefully handle missing, empty, or unreadable history files by proceeding without history context.
- **FR-011**: The system MUST provide a `hey init` command that installs a shell hook into the user's shell configuration (`.zshrc`/`.bashrc`) to capture command output.
- **FR-012**: The shell hook MUST capture each command's stdin command, stdout, stderr, and exit code, writing entries to `~/.config/hey/history.json`.
- **FR-013**: The existing redaction system MUST be applied to stdout and stderr content at context injection time (before sending to the AI), using the same redaction pipeline that applies to command strings.
- **FR-014**: The history file MUST be flushed (cleared) when a new terminal session starts, so that only commands from the current session are recorded.
- **FR-015**: Each terminal session MUST write to an isolated history scope, so that multiple concurrent terminal tabs/windows do not mix their context.
- **FR-016**: When a terminal session ends (closed), the history data from that session MUST NOT persist for future sessions.

### Key Entities

- **Context Item**: A unit of context injected into the AI prompt. Contains a type (stdin/history), content (command + output), and a short-format timestamp.
- **History Entry**: A record of a terminal command with its associated stdout, stderr, and timestamp. Captured by a shell hook (installed via `hey init`) and stored in a session-scoped history file. Retrieved in reverse chronological order. Only entries from the current terminal session are included.
- **Shell Hook**: A shell function added to the user's `.zshrc`/`.bashrc` via `hey init` that wraps command execution to capture stdout, stderr, and exit code, writing each entry to a session-scoped history file. On session start, the hook flushes any previous history so each session begins clean.
- **Config Namespace**: The `hey config` command group, containing `api` and `context` subcommands.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of piped invocations include both the command and its output in the AI context.
- **SC-002**: History entries sent as context contain command, stdout, stderr, and timestamp for every entry where output data is available.
- **SC-003**: All timestamps throughout the system use the short `YY-MM-DD-HH:MM:SS` format with zero instances of the old ISO-8601 format.
- **SC-004**: Every non-piped `hey` invocation includes history context in the API request payload.
- **SC-005**: `hey config api` fully replaces `hey set config` with identical interactive functionality.
- **SC-006**: Users can discover config subcommands by running `hey config` without arguments.
- **SC-007**: After closing and reopening a terminal, zero history entries from the previous session appear in the AI context.
- **SC-008**: In a multi-tab setup, each tab's `hey` invocations contain only that tab's session history with no cross-contamination.

## Assumptions

- The originating command for piped input is detected via process tree inspection using `ps` (works on both macOS and Linux). For a pipeline like `cmd | hey`, the shell spawns both processes in a pipeline group; `hey` walks the process tree to find sibling pipeline processes. If detection fails, the system falls back to labeling it as "piped input" without a command name.
- A shell hook installed via `hey init` captures stdout, stderr, and exit code for each command and writes entries to `~/.config/hey/history.json`. The system reads from this file instead of native shell history files for context injection.
- Truncation limit for large stdout/stderr in history entries is 50 lines per stream (tail kept), applied at capture time by the shell hook.
- The old `hey set config` command will be fully removed (not deprecated with a redirect), keeping the codebase clean.
- History is session-scoped. Each terminal session gets its own isolated history scope (e.g., using a unique session identifier). When a session starts, the shell hook flushes any previous data for that scope. Multiple concurrent terminal tabs each have independent scopes. When a terminal is closed, its session data is not preserved for future sessions.

# Feature Specification: hey — Terminal AI Helper CLI

**Feature Branch**: `001-hey-terminal-cli`
**Created**: 2026-02-20
**Status**: Draft
**Input**: User description: "Build a minimal terminal AI helper CLI named `hey`"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask a Question via Prompt (Priority: P1)

A user opens their terminal and types `hey how can I check system status`.
The CLI gathers recent terminal context (shell history), sends the prompt
along with that context to the OpenAI API, shows a brief loading indicator
while waiting, and prints only the assistant's answer to stdout.

**Why this priority**: This is the core value proposition — getting an AI
answer in the terminal with zero friction. Without this, the tool has no
purpose.

**Independent Test**: Run `hey what is my current directory` in a terminal
and verify that a relevant answer is printed to stdout with no extraneous
output. Confirm a loading indicator appears while waiting.

**Acceptance Scenarios**:

1. **Given** the user has a valid API key configured, **When** the user
   runs `hey how do I list running processes`, **Then** the CLI displays a
   loading indicator, sends the prompt with recent shell history to the
   OpenAI API, and prints only the assistant's answer to stdout.
2. **Given** the user has a valid API key configured, **When** the user
   runs `hey check disk usage`, **Then** the loading indicator disappears
   once the response arrives and only the answer text is printed.
3. **Given** no API key is configured, **When** the user runs
   `hey anything`, **Then** the CLI prints a clear error message directing
   the user to run `hey set config`.

---

### User Story 2 - Pipe Input as Context (Priority: P1)

A user pipes command output into `hey` to ask a question about it. For
example: `cat error.log | hey what went wrong here`. The piped stdin
content is used as context instead of shell history.

**Why this priority**: Piped input is a fundamental Unix workflow pattern
and is equally critical to the core experience as direct prompts.

**Independent Test**: Run `echo "segfault at 0x0" | hey explain this error`
and verify the response references the piped content.

**Acceptance Scenarios**:

1. **Given** the user pipes text via stdin, **When** the user runs
   `cat /var/log/syslog | hey summarize recent errors`, **Then** the CLI
   uses the piped content as context (not shell history) and prints a
   relevant answer.
2. **Given** the user pipes an empty stdin, **When** the user runs
   `echo "" | hey help`, **Then** the CLI falls back to shell history
   context gracefully.

---

### User Story 3 - Configure API Settings (Priority: P2)

A new user runs `hey set config` to interactively set up their API key and
preferred model. The CLI prompts for each value and stores them in a local
configuration file.

**Why this priority**: Configuration is required before the tool can be
used, but it is a one-time setup action rather than the core experience.

**Independent Test**: Run `hey set config`, enter an API key and model
selection, then verify the config file exists at `~/.config/hey/config.json`
with the entered values.

**Acceptance Scenarios**:

1. **Given** no configuration file exists, **When** the user runs
   `hey set config`, **Then** the CLI interactively prompts for API key
   and model, creates `~/.config/hey/config.json`, and stores the values.
2. **Given** a configuration file already exists, **When** the user runs
   `hey set config`, **Then** the CLI shows current values and allows the
   user to update them.
3. **Given** the user completes configuration, **When** the user
   subsequently runs `hey hello`, **Then** the stored API key and model
   are used for the request.

---

### User Story 4 - Automatic Shell History Context (Priority: P2)

When no stdin is piped, the CLI automatically reads a recent window of
commands from the user's shell history file (`.bash_history` or
`.zsh_history`) and includes it as context with the prompt.

**Why this priority**: This enriches answers with terminal context but is
a secondary enhancement to the core prompt-and-answer flow.

**Independent Test**: Run several commands in the terminal, then run
`hey what did I just do`. Verify the answer references recent commands.

**Acceptance Scenarios**:

1. **Given** the user is using zsh, **When** the user runs `hey` with a
   prompt, **Then** the CLI reads the last N lines from `~/.zsh_history`
   and includes them as context.
2. **Given** the user is using bash, **When** the user runs `hey` with a
   prompt, **Then** the CLI reads the last N lines from `~/.bash_history`
   and includes them as context.
3. **Given** no shell history file is found, **When** the user runs `hey`
   with a prompt, **Then** the CLI proceeds without history context and
   does not error.

---

### Edge Cases

- What happens when the API key is invalid or expired? The CLI MUST display
  a clear, actionable error (e.g., "Invalid API key. Run `hey set config`
  to update it.").
- What happens when the network is unreachable? The CLI MUST display a
  human-readable error (e.g., "Could not reach OpenAI API. Check your
  internet connection.").
- What happens when the user runs `hey` with no arguments? The CLI MUST
  display a brief usage message showing correct syntax.
- What happens when the shell history file is very large? The CLI MUST
  read only a bounded recent window (last 50 entries), not the entire file.
- What happens when the API response is empty? The CLI MUST display a
  fallback message (e.g., "No response received. Try rephrasing your
  question.").
- What happens when `hey set config` is run with extra arguments (e.g.,
  `hey set config foo`)? The CLI MUST ignore extra arguments or display
  usage help.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The CLI MUST accept a free-form prompt as positional
  arguments: `hey <prompt...>`.
- **FR-002**: The CLI MUST send the prompt along with terminal context to
  the OpenAI API using the official OpenAI API only (no unofficial
  wrappers or third-party clients).
- **FR-003**: The CLI MUST display a loading indicator (spinner or
  "Thinking..." text) on stderr while waiting for the API response.
- **FR-004**: The CLI MUST print only the assistant's answer to stdout,
  with no additional formatting, headers, or metadata.
- **FR-005**: The CLI MUST detect piped stdin and use its content as
  terminal context when available.
- **FR-006**: When no stdin is piped, the CLI MUST read the last 50 lines
  from the user's shell history file (`.zsh_history` for zsh,
  `.bash_history` for bash) as terminal context.
- **FR-007**: The CLI MUST provide a `hey set config` subcommand that
  interactively prompts for API key and model name.
- **FR-008**: Configuration MUST be stored in
  `~/.config/hey/config.json` as a JSON file.
- **FR-009**: The CLI MUST NOT provide any subcommands beyond
  `hey <prompt...>` and `hey set config`.
- **FR-010**: The CLI MUST display an actionable error message when no
  API key is configured, directing the user to `hey set config`.
- **FR-011**: The CLI MUST handle network errors and API errors
  gracefully with human-readable messages on stderr.

### Key Entities

- **Config**: Stores user settings — API key (string, required), model
  name (string, required, defaults to a standard OpenAI chat model).
- **Prompt Context**: The assembled payload sent to the API — user's
  prompt text plus terminal context (piped stdin or shell history).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can install and configure `hey` and get their first
  answer within 2 minutes of initial setup.
- **SC-002**: The time from pressing Enter to seeing the loading
  indicator MUST be under 200 milliseconds.
- **SC-003**: The CLI produces only the assistant's answer on stdout —
  zero extraneous lines (loading indicators, debug output, metadata) in
  stdout output.
- **SC-004**: Running `hey set config` stores valid configuration that
  persists across terminal sessions and is immediately usable.
- **SC-005**: When stdin is piped, the assistant's response is
  contextually relevant to the piped content at least 90% of the time
  for straightforward queries.
- **SC-006**: All error conditions (no config, bad API key, no network)
  produce a human-readable message with a suggested next action.

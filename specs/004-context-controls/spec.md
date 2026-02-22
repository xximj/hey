# Feature Specification: Context Controls

**Feature Branch**: `004-context-controls`
**Created**: 2026-02-22
**Status**: Draft
**Input**: User description: "Context visibility, configuration, redaction, and manual editing for hey CLI"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Debug Context Inspection (Priority: P1)

A user runs `hey debug context` and sees the **exact JSON payload** that
would be sent to the model. The output is pretty-printed JSON showing each
context item with its `type`, `content`, and `time` fields. Adding `--raw`
outputs minified JSON instead. No API call is made.

**Why this priority**: Users must be able to see what data leaves their
terminal before trusting the tool. Transparency is the foundation of all
other context controls.

**Independent Test**: Run `hey debug context` with known shell history and
verify the output matches the expected JSON structure.

**Acceptance Scenarios**:

1. **Given** the user has shell history, **When** they run `hey debug context`,
   **Then** pretty-printed JSON is output to stdout showing context items
   with `type`, `content`, and `time` fields.
2. **Given** the user runs `hey debug context --raw`, **Then** the output
   is minified (single-line) JSON.
3. **Given** the user pipes input (`echo "log data" | hey debug context`),
   **Then** the stdin content appears as a context item with `type: "stdin"`.
4. **Given** no API key is configured, **When** the user runs
   `hey debug context`, **Then** context is still displayed (no API call needed).

---

### User Story 2 - Context Configuration (Priority: P1)

A user runs `hey config context` to set context collection preferences.
They can configure: `history_limit` (number of recent commands), `mode`
(`auto | history | stdin`), `redact` (`true | false`), and `redact_level`
(`basic | aggressive`). Settings persist in `~/.config/hey/config.json`.

**Why this priority**: Users need control over what context is collected
to reduce noise and improve answer quality.

**Independent Test**: Run `hey config context`, set values, then verify
they persist in the config file and affect subsequent context collection.

**Acceptance Scenarios**:

1. **Given** the user runs `hey config context`, **Then** an interactive
   prompt shows current values and allows changing each setting.
2. **Given** the user sets `history_limit` to 10, **When** context is
   collected, **Then** only the last 10 history lines are included.
3. **Given** the user sets `mode` to `stdin`, **When** no stdin is piped,
   **Then** no context is collected (history is skipped).
4. **Given** the user sets `mode` to `history`, **When** stdin is piped,
   **Then** stdin is ignored and only history is used.
5. **Given** settings are saved, **When** the config file is read, **Then**
   all context settings appear under a `"context"` key.

---

### User Story 3 - Automatic Secret Redaction (Priority: P1)

The tool automatically detects and replaces common secrets in context with
`[REDACTED]` before sending to the API. Redaction is on by default and can
be bypassed with `--no-redact`.

**Why this priority**: Accidental credential leakage is a critical security
concern. Default-on redaction prevents the most common cases.

**Independent Test**: Pass context containing known secret patterns and
verify they are replaced with `[REDACTED]`.

**Acceptance Scenarios**:

1. **Given** context contains `sk-abc123def456`, **When** sent to the API,
   **Then** the value is replaced with `[REDACTED]`.
2. **Given** context contains `AKIAIOSFODNN7EXAMPLE`, **Then** it is
   redacted.
3. **Given** context contains `password=hunter2`, **Then** `hunter2` is
   replaced with `[REDACTED]`.
4. **Given** context contains `export MY_API_KEY=secret123`, **Then**
   `secret123` is replaced with `[REDACTED]`.
5. **Given** the user passes `--no-redact`, **Then** no redaction occurs.
6. **Given** `redact_level` is `aggressive`, **Then** additional patterns
   are matched (e.g., hex strings > 32 chars, base64 blobs > 40 chars).
7. **Given** `hey debug context` is run, **Then** the output shows the
   redacted version (what would actually be sent).

---

### User Story 4 - Manual Context Editing (Priority: P2)

Users can manually edit context before it is sent. Two mechanisms:
(a) `hey debug context --edit` opens `$EDITOR` with the context JSON; the
user edits/deletes items and saves; the modified context is used.
(b) `hey --exclude "pattern"` removes context items matching the pattern
before sending.

**Why this priority**: Automated redaction cannot catch everything. Users
need an escape hatch for sensitive data the tool does not detect.

**Independent Test**: Run with `--edit` flag and verify the editor is
invoked and saved changes are respected. Run with `--exclude` and verify
matching items are removed.

**Acceptance Scenarios**:

1. **Given** the user runs `hey debug context --edit`, **Then** `$EDITOR`
   opens with the current context JSON.
2. **Given** the user deletes an item in the editor and saves, **Then** the
   deleted item is not in the final context.
3. **Given** the user runs `hey --exclude "password" "what happened"`,
   **Then** any context item whose content matches "password" is removed.
4. **Given** the user passes `--exclude-file patterns.txt`, **Then** each
   line in the file is treated as an exclude pattern.

---

### Edge Cases

- What happens when `$EDITOR` is not set? Fall back to `vi`.
- What happens when the user saves empty context in the editor? Send the
  prompt with no context attached.
- What happens when `--exclude` matches all items? Send with no context.
- What happens when redaction removes all meaningful content from an item?
  The item is kept with `[REDACTED]` content.
- What happens when `debug context` is run with `--edit` but no context
  exists? Open the editor with an empty JSON array `[]`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The CLI MUST support `hey debug context` to display the exact
  context payload as pretty-printed JSON without making an API call.
- **FR-002**: `hey debug context --raw` MUST output minified JSON.
- **FR-003**: `hey config context` MUST allow interactive configuration of
  `history_limit`, `mode`, `redact`, and `redact_level`.
- **FR-004**: Context configuration MUST persist in `~/.config/hey/config.json`
  under a `"context"` key.
- **FR-005**: Context MUST be structured as a JSON array of objects, each
  with `type` (string), `content` (string), and `time` (ISO-8601 string).
- **FR-006**: The `type` field MUST be one of: `history`, `stdin`.
  (Values `input` and `output` are reserved for future shell integration and
  MUST NOT be used in Feature 004.)
- **FR-007**: Context items MUST be in chronological order.
- **FR-008**: Redaction MUST be enabled by default (`redact: true`).
- **FR-009**: Basic redaction MUST detect: `sk-*` keys, AWS keys (`AKIA*/ASIA*`),
  `password=`, `token=`, `api_key=`, `secret=` patterns, and env vars
  matching `*_KEY`, `*_TOKEN`, `*_SECRET`, `PASSWORD`.
- **FR-010**: Aggressive redaction MUST additionally detect hex strings > 32
  chars and base64 blobs > 40 chars.
- **FR-011**: `--no-redact` flag MUST bypass all redaction for that run.
- **FR-012**: `hey debug context --edit` MUST open `$EDITOR` (fallback `vi`)
  with the context JSON for manual editing.
- **FR-013**: `hey --exclude "pattern"` MUST remove context items whose
  `content` field contains the pattern as a case-sensitive substring
  (repeatable flag).
- **FR-014**: `hey --exclude-file path` MUST read patterns from a file
  (one per line).
- **FR-015**: The `history_limit` config MUST control how many recent
  history lines are included (default: 20).
- **FR-016**: The `mode` config MUST control context source: `auto` (current
  behavior), `history` (history only), `stdin` (stdin only).
- **FR-017**: `debug context` output MUST equal the real payload sent to
  the API (after redaction and exclusions).
- **FR-018**: All new code MUST use only Python stdlib (no new dependencies).
- **FR-019**: `hey --no-context "prompt"` MUST send the prompt with no context
  attached (no history, no stdin). Overrides all context settings for that run.

### Non-Functional Requirements

- **NFR-001**: Context collection + redaction MUST complete within 100ms.
- **NFR-002**: Redaction patterns MUST be compiled once and reused.
- **NFR-003**: Config reads MUST not add measurable latency to startup.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `hey debug context` outputs valid JSON matching the send payload.
- **SC-002**: Config changes via `hey config context` persist across sessions.
- **SC-003**: All FR-009 secret patterns are detected and redacted in test suite.
- **SC-004**: `--no-redact` bypasses redaction completely.
- **SC-005**: `--exclude` removes matching context items.
- **SC-006**: Editor flow (`--edit`) modifies context as expected.
- **SC-007**: Context JSON uses the specified `type`/`content`/`time` structure.
- **SC-008**: No new external dependencies introduced.
- **SC-009**: `--no-context` sends prompt with zero context items.

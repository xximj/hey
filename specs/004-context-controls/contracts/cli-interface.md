# CLI Interface Contract: Context Controls (Feature 004)

**Date**: 2026-02-22

## Command Extensions

### Existing commands (modified)

#### `hey <prompt...>`

**New optional flags**:

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--no-redact` | boolean | `false` | Bypass secret redaction for this run |
| `--exclude <pattern>` | string (repeatable) | none | Remove context items matching pattern |
| `--exclude-file <path>` | string | none | Read exclude patterns from file (one per line) |
| `--no-context` | boolean | `false` | Send prompt with no context at all |

**Behavior changes**:
- Context is now structured as JSON array of `ContextItem` objects internally
- Context is redacted before sending (unless `--no-redact`)
- Excluded patterns filter context items before sending
- The user message format changes to embed structured context

### New commands

#### `hey debug context`

**Purpose**: Display the exact context payload without making an API call.

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--raw` | boolean | `false` | Output minified JSON instead of pretty-printed |
| `--edit` | boolean | `false` | Open context in `$EDITOR` for manual editing |
| `--no-redact` | boolean | `false` | Show context before redaction |

**Output**: JSON to stdout.

**Exit codes**:
- `0`: Success
- `1`: Error (e.g., editor failed, invalid JSON after edit)

**No API key required**: This command does not call the API.

#### `hey config context`

**Purpose**: Interactive configuration of context settings.

**Prompts** (in order):
1. `History limit [current: 20]:` — integer
2. `Mode [current: auto]:` — one of: auto, history, stdin
3. `Redact [current: true]:` — true/false
4. `Redact level [current: basic]:` — one of: basic, aggressive

**Output**: Confirmation message to stderr.

**Exit codes**:
- `0`: Success
- `1`: Error (e.g., invalid input, write failure)

## Argument Parsing Changes

Current parsing in `main.py` is manual (`sys.argv[1:]`). The new commands follow the existing pattern:

```python
# Existing
args[0] == "set" and args[1] == "config"  → hey set config

# New
args[0] == "debug" and args[1] == "context"  → hey debug context
args[0] == "config" and args[1] == "context"  → hey config context
```

**Flag extraction**: Before joining args into a prompt, extract known flags (`--no-redact`, `--exclude`, `--exclude-file`, `--no-context`, `--raw`, `--edit`). Remaining args form the prompt.

## Internal Function Contracts

### `collect_context(config, stdin_data=None) → List[ContextItem]`

**Location**: New module `src/hey_cli/context.py`

**Parameters**:
- `config`: dict — full config including `context` sub-dict
- `stdin_data`: str | None — piped stdin content (if any)

**Returns**: List of `ContextItem` dicts, chronologically ordered.

**Behavior**:
- Reads `context.mode` to determine source
- Reads `context.history_limit` to cap history lines
- Does NOT apply redaction (caller's responsibility)

### `redact(text, level="basic") → str`

**Location**: New module `src/hey_cli/redact.py`

**Parameters**:
- `text`: str — content to redact
- `level`: str — `"basic"` or `"aggressive"`

**Returns**: Text with secrets replaced by `[REDACTED]`.

### `redact_context(items, level="basic") → List[ContextItem]`

**Location**: `src/hey_cli/redact.py`

**Parameters**:
- `items`: List[ContextItem] — context items to redact
- `level`: str — redaction level

**Returns**: New list with redacted content fields. Items with empty content after redaction are preserved (content becomes `[REDACTED]`).

### `apply_exclusions(items, patterns) → List[ContextItem]`

**Location**: `src/hey_cli/context.py`

**Parameters**:
- `items`: List[ContextItem] — context items
- `patterns`: List[str] — patterns to match against content

**Returns**: Filtered list with matching items removed.

### `edit_context(items) → List[ContextItem]`

**Location**: `src/hey_cli/context.py`

**Parameters**:
- `items`: List[ContextItem] — current context items

**Returns**: Modified list after user editing in `$EDITOR`.

**Side effects**: Opens editor, creates/deletes temp file.

### `format_context_message(items) → str`

**Location**: `src/hey_cli/context.py`

**Parameters**:
- `items`: List[ContextItem] — final context items

**Returns**: Formatted string for the user message content.

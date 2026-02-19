# Render Module Contract

**Branch**: `002-terminal-markdown-render` | **Date**: 2026-02-20

## Public Interface

### `render(text: str) -> str`

Transform a Markdown string into ANSI-formatted terminal output.

**Input**: Raw text string, potentially containing Markdown syntax.
**Output**: Formatted string with ANSI escape codes (when stdout is a
terminal) or cleaned plain text (when piped).

**Behavior by element**:

| Input | Terminal Output | Piped Output |
|-------|----------------|--------------|
| `## Heading` | `\x1b[1mHeading\x1b[0m` (bold, blank line before) | `Heading` |
| `**bold**` | `\x1b[1mbold\x1b[0m` | `bold` |
| `*italic*` | `\x1b[3mitalic\x1b[0m` | `italic` |
| `` `code` `` | `\x1b[7mcode\x1b[0m` (reverse) | `code` |
| `` ``` ``...`` ``` `` | `  \x1b[2m│\x1b[0m {line}` (dim border) | `  {line}` |
| `- item` | `  • item` | `  • item` |
| `1. item` | `  1. item` | `  1. item` |
| `---` | `────────────────` (40 × `─`) | `────────────────` |

**Edge cases**:

| Condition | Behavior |
|-----------|----------|
| No Markdown in text | Text passes through unchanged |
| Unclosed `**` or `*` | Raw markers displayed as-is |
| Markdown inside fenced code | Treated as literal, not rendered |
| Empty input | Returns empty string |
| `NO_COLOR` env var set | No ANSI codes emitted |
| `FORCE_COLOR` env var set | ANSI codes emitted even when piped |

## Integration Point

**File**: `src/hey_cli/main.py`
**Location**: Line 81 (`print(answer)`)
**Change**: Replace `print(answer)` with:
```
from hey_cli.render import render
print(render(answer))
```

This is the only change to existing code. All rendering logic is
encapsulated in the new `render.py` module.

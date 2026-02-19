# Data Model: Terminal Markdown Rendering

**Branch**: `002-terminal-markdown-render` | **Date**: 2026-02-20

## Entities

This feature introduces no persistent entities or data storage.
All processing is in-memory, transforming a string input to a string
output.

### RenderContext

In-memory state during rendering. Not persisted.

| Field | Type | Description |
|-------|------|-------------|
| `in_fence` | boolean | Whether the current line is inside a fenced code block |
| `use_ansi` | boolean | Whether to emit ANSI codes (True for terminal, False for pipe) |

### Input/Output

| Direction | Type | Description |
|-----------|------|-------------|
| Input | string | Raw AI response text (may contain Markdown) |
| Output | string | Formatted text with ANSI codes (terminal) or plain text (piped) |

## Processing Pipeline

```
Raw AI response (string)
  │
  ├─ stdout is terminal? → render with ANSI codes
  │    ├─ Line-by-line state machine
  │    ├─ Track in_fence for code blocks
  │    ├─ Apply regex inline substitutions (bold, italic, code)
  │    └─ Output formatted string
  │
  └─ stdout is piped? → strip Markdown syntax minimally
       └─ Remove fence markers, heading markers
       └─ Preserve plain text content
```

## Supported Markdown Elements

| Element | Syntax | Rendering |
|---------|--------|-----------|
| Heading 1-4 | `# ` to `#### ` | Bold text, blank line before |
| Bold | `**text**` | ANSI bold |
| Italic | `*text*` | ANSI italic |
| Fenced code | `` ``` `` ... `` ``` `` | Dim `│` left-border, literal content |
| Inline code | `` `text` `` | ANSI reverse video |
| Unordered list | `- item` | Bullet `•` with indent |
| Ordered list | `1. item` | Number with indent |
| Horizontal rule | `---` | `─` repeated line |

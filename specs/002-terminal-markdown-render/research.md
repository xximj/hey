# Research: Terminal Markdown Rendering

**Branch**: `002-terminal-markdown-render` | **Date**: 2026-02-20

## 1. ANSI Escape Codes

**Decision**: Use standard SGR (Select Graphic Rendition) codes:

| Purpose | Code | Python |
|---------|------|--------|
| Bold | `ESC[1m` | `'\x1b[1m'` |
| Italic | `ESC[3m` | `'\x1b[3m'` |
| Dim | `ESC[2m` | `'\x1b[2m'` |
| Reverse | `ESC[7m` | `'\x1b[7m'` |
| Reset | `ESC[0m` | `'\x1b[0m'` |

**Rationale**: These are universally supported across macOS Terminal,
iTerm2, kitty, Alacritty, WezTerm, and modern Windows Terminal. Italic
(`ESC[3m`) may render as reverse on old xterm — acceptable fallback.
Always use full reset (`ESC[0m`) at end of spans for simplicity.
**Alternatives considered**:
- Selective attribute-off codes (`ESC[22m`, `ESC[23m`): More complex,
  needed only for nested spans. Rejected for minimal renderer.

## 2. Markdown Parsing Approach

**Decision**: Line-by-line state machine with regex inline substitutions
**Rationale**: Fenced code blocks require tracking an `in_fence` boolean
across lines — a state machine handles this trivially. Inline formatting
(bold, italic, inline code) is handled via three `re.sub()` calls per
line. Malformed Markdown (unclosed `**`) naturally passes through
unchanged because the non-greedy regex `.+?` requires a closing
delimiter. Total implementation: ~40 non-blank lines.
**Alternatives considered**:
- Full-text regex: Cannot exclude code block content from inline
  processing without splitting first. Adds same complexity. Rejected.
- Tokenizer/parser: ~105+ lines for a minimal subset. Overkill. Rejected.

## 3. Pipe Detection

**Decision**: `sys.stdout.isatty()` with `NO_COLOR`/`FORCE_COLOR` env
var support
**Rationale**: `isatty()` returns `False` when piped or redirected.
`NO_COLOR` (no-color.org) is the de facto standard. `FORCE_COLOR` allows
CI/CD to force ANSI output. This matches FR-010.
**Alternatives considered**:
- `os.isatty(sys.stdout.fileno())`: Raises on `StringIO`. Rejected.
- `TERM=dumb` check: Less standard than `NO_COLOR`. Rejected.

## 4. Code Block Rendering

**Decision**: Dim left-border with `│` character: `  │ {line}`
**Rationale**: The box-drawing vertical bar provides a clear visual
boundary at a glance. Dim applied only to the border, not the code
content, preserving readability. Two-space indent before the border
offsets the block from prose.
**Alternatives considered**:
- 4-space indent only: No visual signal, ambiguous. Rejected.
- Dim entire code line: Reduces readability. Rejected.
- Reverse video for blocks: Too visually heavy. Rejected.

**Inline code**: Reverse video (`ESC[7m]`) — conventional terminal
rendering, universally supported, visually distinct.

## 5. Performance

**Decision**: Regex line-by-line rendering — ~0.1ms for 2000 chars
**Rationale**: Benchmarked at 0.04-0.19ms depending on Markdown density.
Under 10ms budget by 50-100x. Pre-compiled regex patterns as module
constants avoid recompilation overhead. No optimization needed.
**Alternatives considered**:
- Pre-splitting into blocks: Adds complexity, no measurable gain. Rejected.

## Summary

| Topic | Decision | Dependency |
|-------|----------|------------|
| ANSI codes | Bold/italic/dim/reverse/reset | None |
| Parsing | Line-by-line state machine + regex | None |
| Pipe detection | `isatty()` + NO_COLOR/FORCE_COLOR | None |
| Code blocks | Dim `│` left-border | None |
| Inline code | Reverse video | None |
| Performance | ~0.1ms per 2000 chars | None |

**Total new dependencies: 0**

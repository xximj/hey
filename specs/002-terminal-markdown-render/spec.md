# Feature Specification: Terminal Markdown Rendering

**Feature Branch**: `002-terminal-markdown-render`
**Created**: 2026-02-20
**Status**: Draft
**Input**: User description: "Add minimal Markdown rendering in the terminal for AI responses"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Render Headings and Bold/Italic Text (Priority: P1)

A user runs `hey how do I use git rebase` and the AI response contains
Markdown headings (`#`, `##`), bold (`**text**`), and italic (`*text*`)
syntax. Instead of displaying raw Markdown characters, the CLI renders
these elements with appropriate terminal formatting — bold text appears
bold, italic text appears italic, and headings are visually distinct
from body text.

**Why this priority**: Headings and emphasis are the most common Markdown
elements in AI responses. Rendering them makes answers immediately more
scannable and readable without any raw syntax noise.

**Independent Test**: Run a query that produces a response with headings
and bold text. Verify the output contains ANSI formatting codes for bold
and headings, and that no raw `**` or `#` markers are visible.

**Acceptance Scenarios**:

1. **Given** the AI returns a response containing `## Step 1`, **When**
   the response is printed, **Then** the heading text is displayed bold
   with a blank line before it, and the `##` markers are not visible.
2. **Given** the AI returns `**important**` in a sentence, **When** the
   response is printed, **Then** "important" appears in bold and the `**`
   markers are not visible.
3. **Given** the AI returns `*note*` in a sentence, **When** the
   response is printed, **Then** "note" appears in italic (or dim/
   underline as a fallback) and the `*` markers are not visible.
4. **Given** the AI returns a response with no Markdown syntax, **When**
   the response is printed, **Then** the plain text is displayed
   unchanged.

---

### User Story 2 - Render Code Blocks and Inline Code (Priority: P1)

A user pipes an error log and asks `hey` to explain it. The AI response
includes fenced code blocks (`` ``` ``) and inline code (`` `text` ``).
The CLI renders code blocks with visual indentation or border markers
and inline code with distinct formatting, making code easy to
distinguish from prose.

**Why this priority**: Code blocks are extremely common in terminal
assistant responses and are the hardest to read when rendered as raw
Markdown. Proper rendering is critical to the tool's core value.

**Independent Test**: Run a query that produces a response with a fenced
code block and inline code. Verify the code block is visually offset
from prose and inline code is distinguishable.

**Acceptance Scenarios**:

1. **Given** the AI returns a fenced code block with a language tag,
   **When** the response is printed, **Then** the code block contents
   are displayed with visual indentation or a left-border marker, the
   fence markers are not visible, and the language tag is not shown in
   the output.
2. **Given** the AI returns `` `ls -la` `` inline, **When** the
   response is printed, **Then** "ls -la" is visually distinct from
   surrounding text (e.g., dim reverse or different styling) and the
   backticks are not visible.
3. **Given** a code block contains leading whitespace for indentation,
   **When** the response is printed, **Then** the internal indentation
   is preserved exactly.

---

### User Story 3 - Render Lists and Horizontal Rules (Priority: P2)

A user asks `hey` for a step-by-step guide. The AI response contains
bullet lists (`- item`), numbered lists (`1. item`), and horizontal
rules (`---`). The CLI renders these with clean indentation and visual
separation.

**Why this priority**: Lists and separators are the next most common
elements after headings and code. They improve scannability of
structured answers.

**Independent Test**: Run a query that produces a bulleted list and a
numbered list. Verify indentation is consistent and list markers are
rendered cleanly.

**Acceptance Scenarios**:

1. **Given** the AI returns a bullet list with `- ` prefixed items,
   **When** the response is printed, **Then** each item is displayed
   with consistent indentation and a visible bullet character.
2. **Given** the AI returns a numbered list, **When** the response is
   printed, **Then** numbers and content are displayed with consistent
   indentation.
3. **Given** the AI returns a `---` horizontal rule, **When** the
   response is printed, **Then** a visual separator line spans the
   terminal width (or a reasonable fixed width).

---

### Edge Cases

- What happens when the AI response contains nested Markdown (e.g., bold
  inside a heading)? The CLI MUST handle nesting gracefully without
  producing garbled output — applying the outermost style at minimum.
- What happens when the AI response contains malformed Markdown (e.g.,
  unclosed `**`)? The CLI MUST display the text as-is rather than
  producing broken formatting.
- What happens when stdout is piped to another command (not a terminal)?
  The CLI MUST strip all ANSI formatting codes and output plain text
  so downstream tools are not affected.
- What happens when the response is plain text with no Markdown? The
  CLI MUST pass it through unchanged.
- What happens when a code block contains Markdown-like syntax (e.g.,
  `**bold**` inside a fenced block)? The CLI MUST NOT render Markdown
  inside code blocks — code content is literal.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The CLI MUST render Markdown headings (`#` through `####`)
  as bold text with a blank line before the heading.
- **FR-002**: The CLI MUST render bold text (`**text**`) using terminal
  bold formatting and remove the marker characters.
- **FR-003**: The CLI MUST render italic text (`*text*`) using terminal
  dim or italic formatting and remove the marker characters.
- **FR-004**: The CLI MUST render fenced code blocks (`` ``` ``) with
  visual indentation or a left-border marker, preserving internal
  whitespace and removing fence markers.
- **FR-005**: The CLI MUST render inline code (`` `text` ``) with
  distinct terminal styling and remove the backtick characters.
- **FR-006**: The CLI MUST render unordered lists (`- ` items) with
  consistent indentation and a bullet character.
- **FR-007**: The CLI MUST render ordered lists (`1. ` items) with
  consistent indentation preserving the numbering.
- **FR-008**: The CLI MUST render horizontal rules (`---`) as a visual
  separator line.
- **FR-009**: The CLI MUST NOT render Markdown syntax inside fenced
  code blocks — all code block content MUST be treated as literal text.
- **FR-010**: The CLI MUST detect when stdout is not a terminal (piped)
  and output plain text without any ANSI escape codes.
- **FR-011**: The CLI MUST handle malformed or unclosed Markdown
  gracefully by displaying the raw text without broken formatting.
- **FR-012**: The CLI MUST NOT add any external runtime dependencies
  for Markdown rendering — the renderer MUST use only standard
  library capabilities and ANSI escape codes.
- **FR-013**: The rendering MUST NOT increase the time from API
  response to displayed output by more than 10 milliseconds for a
  typical response (under 2000 characters).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: AI responses containing Markdown headings, bold, and code
  blocks are visually distinguishable from prose without the user
  needing to mentally parse raw Markdown syntax.
- **SC-002**: The rendering adds less than 10 milliseconds of latency
  to the output pipeline for typical responses.
- **SC-003**: When output is piped to another command, zero ANSI escape
  codes are present in the output stream.
- **SC-004**: Malformed Markdown never produces garbled, unreadable, or
  truncated output — the text is always fully visible.
- **SC-005**: Existing plain-text responses (no Markdown) are displayed
  identically to the current behavior with no regressions.

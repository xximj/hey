# Feature Specification: Refine Heading & Italic Rendering

**Feature Branch**: `003-refine-heading-render`
**Created**: 2026-02-22
**Status**: Draft
**Input**: User description: "Refine markdown rendering: remove italic, update heading style with underlines"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Updated Heading Style with Underlines (Priority: P1)

A user runs `hey how do I use git rebase` and the AI response contains
Markdown headings. Instead of the current rendering (which strips the `#`
markers and adds a blank line before), the CLI now renders headings as
bold text that preserves the `#` prefix so the user can see the heading
level, followed by an underline on the next line. For `#` (H1) headings,
the underline uses a double-line style (`════`). For all other heading
levels (`##`, `###`, `####`), the underline uses a single-line style
(`────`).

**Why this priority**: Headings are the most common structural element in
AI responses. Preserving the `#` prefix communicates heading level at a
glance, and the underline provides clear visual separation from body text
without consuming a blank line.

**Independent Test**: Pass text with `# H1` and `## H2` to the renderer
and verify `#` prefix is preserved, text is bold, H1 has `═` underline,
and H2 has `─` underline.

**Acceptance Scenarios**:

1. **Given** the AI returns `# Getting Started`, **When** the response is
   printed, **Then** the output shows `# Getting Started` in bold on one
   line followed by `══════════════════` on the next line.
2. **Given** the AI returns `## Step 1`, **When** the response is
   printed, **Then** the output shows `## Step 1` in bold on one line
   followed by `──────────` on the next line.
3. **Given** the AI returns `### Details`, **When** the response is
   printed, **Then** the output shows `### Details` in bold on one line
   followed by `──────────` on the next line (same single-line style as
   H2).
4. **Given** the AI returns `#### Note`, **When** the response is
   printed, **Then** the output shows `#### Note` in bold with a single
   underline.
5. **Given** the heading underline, **Then** the underline length MUST
   match the visible length of the heading text (including the `#`
   prefix and space).

---

### User Story 2 - Remove Italic Rendering (Priority: P1)

The CLI currently renders `*text*` with italic ANSI formatting. This
feature removes italic rendering entirely — `*text*` is now passed
through as-is without any transformation. Only bold (`**text**`) and
other elements continue to be rendered.

**Why this priority**: Italic rendering is being removed per user
request. This is a simplification that reduces visual noise and avoids
ambiguity between single-star emphasis and list markers.

**Independent Test**: Pass text with `*italic*` to the renderer and
verify the asterisks and text are displayed unchanged with no ANSI
formatting applied.

**Acceptance Scenarios**:

1. **Given** the AI returns `this is *italic* text`, **When** the
   response is printed, **Then** the output shows `this is *italic* text`
   unchanged — asterisks visible, no ANSI codes applied.
2. **Given** the AI returns `**bold** and *italic*`, **When** the
   response is printed, **Then** bold is rendered with ANSI bold but
   italic is left as raw `*italic*`.

---

### Edge Cases

- What happens when a heading is the first line of the response? The
  underline MUST appear directly below without a leading blank line.
- What happens when a heading is followed immediately by another heading?
  Each heading MUST get its own underline.
- What happens when the response contains `*text*` that was previously
  rendered as italic? It MUST now pass through unchanged.
- What happens when piped? The heading text (with `#` prefix) MUST be
  printed plain, with underlines using the same Unicode characters but no
  ANSI bold applied to the heading text.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The CLI MUST render headings (`#` through `####`) as bold
  text that preserves the `#` prefix and the space after it.
- **FR-002**: The CLI MUST display an underline on the line immediately
  following each heading.
- **FR-003**: For `#` (H1) headings, the underline MUST use the double-
  line character (`═`, U+2550) repeated to match the heading text length.
- **FR-004**: For `##`, `###`, and `####` headings, the underline MUST
  use the single-line character (`─`, U+2500) repeated to match the
  heading text length.
- **FR-005**: The CLI MUST NOT add a blank line before headings (removing
  the previous behavior).
- **FR-006**: The CLI MUST NOT render italic text (`*text*`). Single-
  asterisk markers MUST be passed through unchanged.
- **FR-007**: The CLI MUST continue to render bold (`**text**`), inline
  code, fenced code blocks, lists, and horizontal rules as before.
- **FR-008**: When stdout is piped, headings MUST be printed with the `#`
  prefix and underlines but without ANSI bold formatting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Heading level is immediately identifiable by the preserved
  `#` prefix without the user needing to infer it from styling alone.
- **SC-002**: H1 headings are visually distinct from H2-H4 headings due
  to the double-line vs single-line underline difference.
- **SC-003**: `*text*` in AI responses is displayed verbatim — zero ANSI
  formatting applied to single-asterisk content.
- **SC-004**: All existing rendering (bold, code blocks, inline code,
  lists, horizontal rules) continues to work identically.
- **SC-005**: Underline length matches the visible heading text length
  for clean visual alignment.

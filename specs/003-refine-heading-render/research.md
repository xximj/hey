# Research: Refine Heading & Italic Rendering

**Branch**: `003-refine-heading-render` | **Date**: 2026-02-22

No unknowns to research. This feature modifies existing behavior with
clear requirements.

## 1. Heading Underline Characters

**Decision**: Use `═` (U+2550, BOX DRAWINGS DOUBLE HORIZONTAL) for H1,
`─` (U+2500, BOX DRAWINGS LIGHT HORIZONTAL) for H2-H4.
**Rationale**: These match the Markdown setext header convention where
`===` denotes H1 and `---` denotes H2. The Unicode box-drawing variants
are cleaner in terminal output.

## 2. Underline Length

**Decision**: Match the visible length of the heading text including the
`#` prefix and space.
**Rationale**: Aligned underlines look intentional. Mismatched lengths
look like bugs.

## 3. Italic Removal

**Decision**: Remove the `_RE_ITALIC` regex substitution entirely. Leave
`*text*` unchanged in output.
**Rationale**: User explicitly requested removal. Simplifies the renderer.

**Total new dependencies: 0**

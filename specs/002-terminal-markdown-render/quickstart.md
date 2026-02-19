# Quickstart: Terminal Markdown Rendering

**Branch**: `002-terminal-markdown-render` | **Date**: 2026-02-20

## What Changed

AI responses from `hey` now render Markdown formatting in the terminal
instead of showing raw Markdown syntax.

## Before vs After

**Before** (raw Markdown):
```
## Step 1
Run **git rebase -i HEAD~3** to start an interactive rebase.
Use `git log --oneline` to check the result.
```

**After** (rendered):
```
Step 1                          ← bold heading
Run git rebase -i HEAD~3 to    ← "git rebase..." is bold
start an interactive rebase.
Use git log --oneline to        ← "git log..." is reverse video
check the result.
```

Code blocks are visually offset:
```
  │ git add .
  │ git commit -m "fix"
```

## No Configuration Needed

Rendering is automatic. No new commands or settings.

## Piped Output

When you pipe `hey` output to another command, ANSI codes are
automatically stripped:

```bash
# Terminal: formatted output
hey how do I list files

# Piped: plain text, no escape codes
hey how do I list files | pbcopy
hey how do I list files > notes.txt
```

## Supported Elements

- Headings (`#` through `####`)
- Bold (`**text**`)
- Italic (`*text*`)
- Fenced code blocks (`` ``` ``)
- Inline code (`` `text` ``)
- Bullet lists (`- item`)
- Numbered lists (`1. item`)
- Horizontal rules (`---`)

## Environment Variables

- `NO_COLOR` — disables all ANSI formatting
- `FORCE_COLOR` — forces ANSI formatting even when piped

## Verify

```bash
# Should show formatted output with bold headings
hey explain the difference between git merge and rebase

# Should show plain text (no escape codes)
hey explain git merge | cat
```

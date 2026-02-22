# ai-in-terminal Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-02-20

## Active Technologies
- Python 3.10+ (existing project) + None new (FR-012 — stdlib only) (002-terminal-markdown-render)
- Python 3.10+ (existing project) + `openai>=2.0.0` (existing, sole external runtime dep). No new dependencies — all new code uses stdlib only. (005-context-injection-fixes)
- File-based — `~/.config/hey/sessions/<session-id>.jsonl` (session history), `~/.config/hey/config.json` (config) (005-context-injection-fixes)

- Python 3.10+ + `openai>=2.0.0` (sole external runtime dependency) (001-hey-terminal-cli)

## Project Structure

```text
src/
tests/
```

## Commands

cd src [ONLY COMMANDS FOR ACTIVE TECHNOLOGIES][ONLY COMMANDS FOR ACTIVE TECHNOLOGIES] pytest [ONLY COMMANDS FOR ACTIVE TECHNOLOGIES][ONLY COMMANDS FOR ACTIVE TECHNOLOGIES] ruff check .

## Code Style

Python 3.10+: Follow standard conventions

## Recent Changes
- 005-context-injection-fixes: Added Python 3.10+ (existing project) + `openai>=2.0.0` (existing, sole external runtime dep). No new dependencies — all new code uses stdlib only.
- 003-refine-heading-render: Added Python 3.10+ (existing project) + None new
- 002-terminal-markdown-render: Added Python 3.10+ (existing project) + None new (FR-012 — stdlib only)


<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->

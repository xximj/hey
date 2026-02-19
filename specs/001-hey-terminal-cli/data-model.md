# Data Model: hey — Terminal AI Helper CLI

**Branch**: `001-hey-terminal-cli` | **Date**: 2026-02-20

## Entities

### Config

Persisted user settings stored at `~/.config/hey/config.json`.

| Field | Type | Required | Default | Constraints |
|-------|------|----------|---------|-------------|
| `api_key` | string | yes | — | Non-empty; starts with `sk-` (informational, not enforced at write time) |
| `model` | string | yes | `gpt-4o` | Non-empty; passed directly to OpenAI API |

**Lifecycle**:
- Created by `hey set config` (interactive prompt)
- Read on every `hey <prompt...>` invocation
- Updated by re-running `hey set config`
- Never deleted by the CLI

**Storage format** (JSON):
```json
{
  "api_key": "sk-...",
  "model": "gpt-4o"
}
```

### PromptContext

In-memory structure assembled per invocation. Not persisted.

| Field | Type | Source | Description |
|-------|------|--------|-------------|
| `user_prompt` | string | `sys.argv[1:]` joined | The user's free-form question |
| `terminal_context` | string or null | stdin or history file | Recent terminal activity for context |
| `context_source` | enum: `stdin`, `history`, `none` | detection logic | How context was obtained |

**Assembly rules** (priority order):
1. If stdin is piped (`sys.stdin.isatty() == False`), read stdin as
   `terminal_context` with `context_source = stdin`.
2. If stdin is interactive, read last 50 lines of shell history as
   `terminal_context` with `context_source = history`.
3. If no history file found, set `terminal_context = None` with
   `context_source = none`.

### APIRequest

In-memory structure mapping PromptContext to an OpenAI chat completion.

| Field | Type | Description |
|-------|------|-------------|
| `model` | string | From config |
| `messages` | list | System message + optional context + user prompt |

**Message construction**:
```
messages = [
  { role: "system", content: <system prompt> },
  { role: "user",   content: <terminal_context + user_prompt> }
]
```

The system prompt instructs the model to act as a concise terminal
assistant. Terminal context (if present) is prepended to the user
message, clearly delimited.

## State Transitions

This is a stateless CLI — no session, no persistence beyond config.
Each invocation follows:

```
START → Load Config → Detect Context → Build Request → Call API → Print Answer → EXIT
         ↓ (missing)
       Error: "Run hey set config"
```

## Relationships

```
Config (persisted)
  └── read by → APIRequest (in-memory)

PromptContext (in-memory)
  └── assembled into → APIRequest.messages

APIRequest
  └── sent to → OpenAI API → response printed to stdout
```

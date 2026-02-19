# CLI Interface Contract: hey

**Branch**: `001-hey-terminal-cli` | **Date**: 2026-02-20

## Commands

### `hey <prompt...>`

Send a free-form question to the AI assistant with terminal context.

**Input**:
- **argv**: One or more positional arguments joined with spaces
- **stdin**: Optional piped input (detected via `isatty()`)

**Output**:
- **stdout**: Assistant's answer text only (no headers, no metadata)
- **stderr**: Loading spinner while waiting; error messages on failure

**Exit codes**:
- `0`: Success — answer printed
- `1`: Error — missing config, API failure, or no arguments

**Examples**:
```bash
# Direct prompt
hey how do I check disk usage

# Piped context
cat error.log | hey what went wrong here

# Multi-word prompt (no quoting needed)
hey check system status for me
```

---

### `hey set config`

Interactively configure API key and model.

**Input**:
- **stdin**: Interactive terminal input (prompts user for values)

**Output**:
- **stderr**: Prompts and confirmation messages
- **stdout**: None
- **Side effect**: Creates/updates `~/.config/hey/config.json`

**Exit codes**:
- `0`: Config saved successfully
- `1`: Error (e.g., cannot write config file)

**Interactive flow**:
```
$ hey set config
API Key [current: sk-...xyz]: sk-new-key-here
Model [current: gpt-4o]: gpt-4o-mini
Config saved to ~/.config/hey/config.json
```

---

### `hey` (no arguments)

**Output**:
- **stderr**: Usage message
- **Exit code**: `1`

**Message**:
```
Usage: hey <prompt...>
       hey set config
```

## Error Messages

All errors are printed to stderr with actionable guidance.

| Condition | Message (stderr) | Exit |
|-----------|-----------------|------|
| No arguments | `Usage: hey <prompt...>\n       hey set config` | 1 |
| No config file / no API key | `Error: No API key configured. Run "hey set config" to set up.` | 1 |
| Invalid/expired API key | `Error: Invalid API key. Run "hey set config" to update it.` | 1 |
| Network unreachable | `Error: Could not reach OpenAI API. Check your internet connection.` | 1 |
| Empty API response | `Error: No response received. Try rephrasing your question.` | 1 |
| Config file write failure | `Error: Could not write config file. Check permissions on ~/.config/hey/` | 1 |

## Config File Format

**Path**: `~/.config/hey/config.json`

```json
{
  "api_key": "sk-...",
  "model": "gpt-4o"
}
```

| Field | Type | Required | Default |
|-------|------|----------|---------|
| `api_key` | string | yes | — |
| `model` | string | yes | `gpt-4o` |

## OpenAI API Usage

**Endpoint**: Chat Completions (`client.chat.completions.create`)
**Method**: Synchronous (non-streaming)

**Request structure**:
```json
{
  "model": "<from config>",
  "messages": [
    {
      "role": "system",
      "content": "You are a concise terminal assistant. Answer questions helpfully and briefly. When suggesting commands, prefer the user's detected shell."
    },
    {
      "role": "user",
      "content": "Recent terminal context:\n<context>\n\nQuestion: <prompt>"
    }
  ]
}
```

**Response**: `completion.choices[0].message.content` → stdout

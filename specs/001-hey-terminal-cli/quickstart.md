# Quickstart: hey — Terminal AI Helper CLI

**Branch**: `001-hey-terminal-cli` | **Date**: 2026-02-20

## Prerequisites

- Python 3.10 or later
- An OpenAI API key ([platform.openai.com](https://platform.openai.com))

## Install

```bash
# Clone and install
git clone <repo-url>
cd ai-in-terminal
pip install .

# Or install in isolation with pipx
pipx install .
```

## Configure

```bash
hey set config
```

You will be prompted for:
1. **API Key** — your OpenAI API key (starts with `sk-`)
2. **Model** — the model to use (default: `gpt-4o`)

Config is saved to `~/.config/hey/config.json`.

## Use

```bash
# Ask a question
hey how do I check disk usage

# Ask about recent terminal activity
hey what did I just do

# Pipe command output for context
cat error.log | hey what went wrong here

# Pipe any text
echo "segfault at 0x0" | hey explain this error
```

The CLI automatically includes your recent shell history as context
(last 50 commands). If you pipe input, that is used instead.

## What to Expect

1. You type `hey <your question>`
2. A spinner appears while the AI thinks
3. The answer is printed to stdout
4. Nothing else — no menus, no sessions, no extra output

## Verify Installation

```bash
# Should print a helpful answer
hey what is the current date

# Should show usage
hey

# Should start interactive config
hey set config
```

## Uninstall

```bash
pip uninstall hey-cli
# Or if installed with pipx:
pipx uninstall hey-cli

# Optionally remove config
rm -rf ~/.config/hey
```

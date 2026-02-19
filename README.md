# hey

Minimal terminal AI helper. Ask questions, get answers — with your recent terminal context included automatically.

```
$ hey how do I find large files on disk
You can use the `find` command:
  find / -type f -size +100M 2>/dev/null
Or with `du` for a sorted summary:
  du -ah / 2>/dev/null | sort -rh | head -20
```

## Install

Requires Python 3.10+.

```bash
pip install .
```

Or in an isolated environment:

```bash
pipx install .
```

## Setup

```bash
hey set config
```

You'll be prompted for your [OpenAI API key](https://platform.openai.com/api-keys) and a model name (default: `gpt-4o`). Config is stored at `~/.config/hey/config.json`.

## Usage

```bash
# Ask anything
hey how do I check disk usage

# Pipe in context
cat error.log | hey what went wrong here

# Works with any text
git diff | hey summarize these changes
```

When you run `hey`, it automatically includes your last 50 shell history commands as context. If you pipe input, that's used as context instead.

Only the answer is printed to stdout. The loading spinner and any errors go to stderr, so `hey` works cleanly in pipelines.

## Commands

| Command | Description |
|---------|-------------|
| `hey <prompt...>` | Ask a question |
| `hey set config` | Configure API key and model |

That's it. No other subcommands, no plugins, no session management.

## How It Works

1. Your prompt is joined from all arguments after `hey`
2. Context is gathered (piped stdin or recent shell history)
3. A spinner appears on stderr while waiting
4. The answer is printed to stdout

## Configuration

Config file: `~/.config/hey/config.json`

```json
{
  "api_key": "sk-...",
  "model": "gpt-4o"
}
```

Re-run `hey set config` at any time to update.

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=hey_cli --cov-report=term-missing

# Lint
ruff check src/ tests/
```

## Uninstall

```bash
pip uninstall hey-cli
rm -rf ~/.config/hey
```

## License

MIT

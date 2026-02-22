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

When you run `hey`, it automatically includes your last 20 shell history commands as context. If you pipe input, that's used as context instead. Secrets are automatically redacted before sending to the API.

Only the answer is printed to stdout. The loading spinner and any errors go to stderr, so `hey` works cleanly in pipelines.

## Commands

| Command | Description |
|---------|-------------|
| `hey <prompt...>` | Ask a question |
| `hey set config` | Configure API key and model |
| `hey config context` | Configure context settings |
| `hey debug context` | Inspect context JSON (no API call) |

## Flags

| Flag | Description |
|------|-------------|
| `--no-redact` | Show raw secrets (skip redaction) |
| `--no-context` | Send prompt without any context |
| `--exclude <pattern>` | Remove context items matching pattern |
| `--exclude-file <path>` | Load exclude patterns from file |
| `--edit` | Open `$EDITOR` to edit context before sending |
| `--raw` | Output minified JSON (with `debug context`) |

## How It Works

1. Your prompt is joined from all arguments after `hey`
2. Context is gathered (piped stdin or recent shell history)
3. Secrets are automatically redacted (`[REDACTED]`)
4. A spinner appears on stderr while waiting
5. The answer is printed to stdout

## Configuration

Config file: `~/.config/hey/config.json`

```json
{
  "api_key": "sk-...",
  "model": "gpt-4o",
  "context": {
    "history_limit": 20,
    "mode": "auto",
    "redact": true,
    "redact_level": "basic"
  }
}
```

### Context settings

| Setting | Values | Default | Description |
|---------|--------|---------|-------------|
| `history_limit` | 1–500 | 20 | Number of shell history lines to include |
| `mode` | auto/history/stdin | auto | Context source (`auto` uses stdin if piped, else history) |
| `redact` | true/false | true | Enable automatic secret redaction |
| `redact_level` | basic/aggressive | basic | `basic` catches API keys and key=value patterns; `aggressive` adds hex/base64 detection |

Run `hey set config` or `hey config context` to update.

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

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
hey config api
```

You'll be prompted for your [OpenAI API key](https://platform.openai.com/api-keys) and a model name (default: `gpt-4o`). Config is stored at `~/.config/hey/config.json`.

### Shell integration (recommended)

```bash
hey init
```

This installs a shell hook into your `.zshrc` or `.bashrc` that captures command output (stdout/stderr, exit codes) per terminal session. Each session gets its own isolated history, so `hey` sees exactly what happened in your current tab. Old session data is automatically cleaned up after 24 hours.

Without `hey init`, context falls back to basic shell history (commands only, no output).

## Usage

```bash
# Ask anything
hey how do I check disk usage

# Pipe in context — hey detects the originating command automatically
cat error.log | hey what went wrong here

# Works with any text
git diff | hey summarize these changes
```

When you pipe input, `hey` automatically detects the command that produced it (e.g. `cat error.log`) and includes both the command and its output as context.

With shell integration (`hey init`), non-piped requests include your recent session history — commands, stdout, stderr, and exit codes. Each terminal tab has isolated history. Secrets are automatically redacted before sending to the API.

Only the answer is printed to stdout. The loading spinner and any errors go to stderr, so `hey` works cleanly in pipelines.

## Commands

| Command | Description |
|---------|-------------|
| `hey <prompt...>` | Ask a question |
| `hey init` | Install shell hook for rich context |
| `hey config api` | Configure API key and model |
| `hey config context` | Configure context settings |
| `hey config` | List available config subcommands |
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
2. Context is gathered:
   - **Piped input**: the originating command is detected via process tree inspection, and both the command and its output are included
   - **No pipe + shell hook**: recent session history (commands, stdout, stderr, exit codes) from the current terminal's JSONL log
   - **No pipe, no hook**: falls back to basic shell history (commands only)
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

Run `hey config api` or `hey config context` to update.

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

If you ran `hey init`, remove the hook block between `# >>> hey init >>>` and `# <<< hey init <<<` from your `~/.zshrc` or `~/.bashrc`.

## License

MIT

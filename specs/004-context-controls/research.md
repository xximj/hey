# Research: Context Controls (Feature 004)

**Date**: 2026-02-22
**Status**: Complete

## R-001: Secret Redaction Patterns

**Decision**: Two-tier redaction system — `basic` (provider-prefixed keys + key=value assignments) and `aggressive` (adds high-entropy hex/base64 with context gating).

**Rationale**: Provider-prefixed keys (OpenAI `sk-*`, AWS `AKIA*`, GitHub `ghp_*`) have near-zero false positive rates and should always be caught. Key=value assignments with sensitive variable names (`*_KEY`, `*_TOKEN`, `*_SECRET`, `*_PASSWORD`) are medium-confidence but high-value. Aggressive mode adds entropy-based detection gated on surrounding context keywords to avoid flagging git SHAs, UUIDs, and image data.

**Alternatives considered**:
- Full entropy scanning on all strings — rejected due to high false positive rate (base64 images, commit hashes, UUIDs)
- Allowlist-only approach — rejected as too permissive; misses novel key formats

### Basic redaction patterns (always on)

| Category | Pattern | Example |
|----------|---------|---------|
| OpenAI keys | `sk-(?:proj\|svcacct\|admin)-[A-Za-z0-9_-]{20,}` | `sk-proj-abc123...` |
| OpenAI legacy | `sk-[A-Za-z0-9]{20,}` | `sk-abc123def456...` |
| AWS Access Key ID | `(?:AKIA\|ASIA)[A-Z2-7]{16}` | `AKIAIOSFODNN7EXAMPLE` |
| GitHub tokens | `(?:ghp\|gho\|ghs\|ghu\|ghr)_[A-Za-z0-9]{36}` | `ghp_abc123...` |
| GitHub fine-grained | `github_pat_\w{82}` | `github_pat_...` |
| Anthropic keys | `sk-ant-(?:api03\|admin01)-[A-Za-z0-9_-]{20,}` | `sk-ant-api03-...` |
| Slack tokens | `xox[bpe]-[0-9-]+[A-Za-z0-9-]+` | `xoxb-123-456-abc` |
| Stripe keys | `(?:sk\|rk)_(?:test\|live)_[A-Za-z0-9]{10,}` | `sk_live_abc123` |
| Google API key | `AIza[0-9A-Za-z_-]{35}` | `AIzaSy...` |
| Shell key=value | `export? VAR_NAME=value` where VAR ends in `_KEY`, `_TOKEN`, `_SECRET`, `_PASSWORD` | `export MY_API_KEY=secret123` |
| Config key=value | `password\|token\|api_key\|secret\|credential` followed by `=` or `:` | `password=hunter2` |
| Connection strings | `scheme://user:password@host` | `postgres://admin:s3cret@db:5432` |
| JWT tokens | `eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+` | `eyJhbGci...` |
| PEM private keys | `-----BEGIN ... PRIVATE KEY-----` blocks | RSA/EC private keys |

### Aggressive redaction patterns (opt-in)

| Category | Pattern | False positive mitigation |
|----------|---------|--------------------------|
| Hex strings 33+ chars | `[0-9a-fA-F]{33,}` | Exclude exactly 40 (git SHA1) and 64 (SHA256) chars |
| Base64 blobs 40+ chars | `[A-Za-z0-9+/]{40,}={0,2}` | Only flag when near a sensitive keyword (`key`, `token`, `secret`, `password`, `credential`, `auth`, `api`, `bearer`) |

### Redaction strategy

- **Redact values, preserve structure**: `export FOO_KEY=[REDACTED]` (not the whole line)
- **Connection strings**: `postgres://user:[REDACTED]@host/db`
- **Prefixed keys**: Replace entire match with `[REDACTED]`
- **PEM blocks**: Preserve headers, redact body
- **False positive allowlist**: git SHAs (40/64 hex), UUIDs, file paths, version strings, template placeholders, repeated chars

---

## R-002: Context JSON Structure & Type Taxonomy

**Decision**: Use `history | stdin` as active types; reserve `input | output` for future shell integration.

**Rationale**: The current codebase only collects shell history (from file) and piped stdin. The `input`/`output` types would represent live-captured commands and their stdout/stderr, which requires shell hooks (`precmd`/`preexec` in zsh, `PROMPT_COMMAND` in bash) — a future feature, not part of Feature 004.

**Type definitions**:
- `history`: a command line read from the shell history file
- `stdin`: raw data piped to `hey` via a Unix pipe
- `input`: (reserved) a command captured live from the current shell session
- `output`: (reserved) stdout/stderr of a specific command captured live

---

## R-003: Timestamp Handling

**Decision**: Use ISO-8601 UTC strings when available, `null` when timestamps are not recorded.

**Rationale**: `null` is the JSON idiom for "value not available." Empty string would violate the ISO-8601 contract. Omitting the field would break schema consistency.

| Shell | Timestamps | Approach |
|-------|-----------|----------|
| Zsh + EXTENDED_HISTORY | Yes, `: epoch:duration;cmd` | Parse epoch → ISO-8601 UTC |
| Zsh without EXTENDED_HISTORY | No | `null` |
| Mixed zsh file | Partial | Per-entry: ISO-8601 if available, else `null` |
| Bash + HISTTIMEFORMAT | Yes, `#epoch` lines | Parse interleaved `#epoch` lines |
| Bash without HISTTIMEFORMAT | No | `null` for all entries |
| Stdin | N/A | `datetime.now(timezone.utc).isoformat()` |

**Implementation note**: `history.py` must be updated to return `(command, timestamp_or_none)` tuples instead of discarding zsh timestamps.

---

## R-004: Default History Limit

**Decision**: Change default from 50 to 20 lines.

**Rationale**:
- 20 commands covers ~10–20 minutes of active terminal use, the relevant window for most queries
- 50 lines frequently spans multiple unrelated tasks, adding noise
- JSON format adds ~50 chars per item of structural overhead, making each line more expensive
- Users can increase via `history_limit` config if needed

**Token cost at 20 lines**: ~400 tokens (~$0.001/query at GPT-4o rates) — negligible.

---

## R-005: Context Mode Defaults

**Decision**: Keep `auto | history | stdin` as the three modes. `auto` is the correct default.

**Rationale**: `auto` mirrors Unix conventions — `isatty()` detection is how every standard tool (cat, grep, wc) decides between pipe and interactive modes.

| Mode | Use case |
|------|----------|
| `auto` (default) | General use; stdin if piped, else history |
| `history` | Explicit "explain my recent work" — ignores piped data |
| `stdin` | Scripted/CI use — ensures history never leaks |

**Future consideration**: `--no-context` flag for ad-hoc context suppression (pure Q&A mode). Not a mode — a per-run override.

---

## R-006: Editor Flow for Manual Editing

**Decision**: Use `$EDITOR` with fallback to `vi`. Write context JSON to a temp file, open editor, read back after editor exits.

**Rationale**: Standard Unix convention. `$EDITOR` is universally supported. `vi` is available on every Unix system.

**Implementation**:
1. Write context JSON (pretty-printed) to a `tempfile.NamedTemporaryFile`
2. Run `subprocess.call([editor, tmpfile_path])`
3. Read file back, parse JSON
4. Delete temp file
5. Use parsed context for the API call

**Alternatives considered**:
- `$VISUAL` then `$EDITOR` then `vi` — over-complicated for a CLI tool; `$EDITOR` alone is sufficient
- Inline editing via readline — poor UX for multi-line JSON; rejected

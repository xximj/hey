"""Tests for secret redaction patterns and levels."""

from hey_cli.redact import redact, redact_context


# ---------------------------------------------------------------------------
# T020: Basic redaction patterns (FR-009)
# ---------------------------------------------------------------------------


class TestBasicRedactionPatterns:
    """Each test covers one FR-009 pattern category for redact(text, level="basic")."""

    # 1. OpenAI project keys (sk-proj-...)
    def test_openai_project_key_redacted(self):
        text = "key is sk-proj-abc123def456ghi789jkl012mno345 here"
        result = redact(text, level="basic")
        assert "sk-proj-abc123def456ghi789jkl012mno345" not in result
        assert "[REDACTED]" in result
        # Surrounding words preserved
        assert "key is" in result
        assert "here" in result

    # 2. OpenAI legacy keys (sk- followed by 20+ chars)
    def test_openai_legacy_key_redacted(self):
        text = "export OPENAI_API_KEY=sk-abcdefghijklmnopqrstuvwx"
        result = redact(text, level="basic")
        assert "sk-abcdefghijklmnopqrstuvwx" not in result
        assert "[REDACTED]" in result

    # 3. AWS access keys (AKIA...)
    def test_aws_access_key_redacted(self):
        text = "aws_access_key_id = AKIAIOSFODNN7EXAMPLE"
        result = redact(text, level="basic")
        assert "AKIAIOSFODNN7EXAMPLE" not in result
        assert "[REDACTED]" in result

    # 4. GitHub tokens (ghp_...)
    def test_github_token_redacted(self):
        token = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghij"
        text = f"git clone https://x:{token}@github.com/repo.git"
        result = redact(text, level="basic")
        assert token not in result
        assert "[REDACTED]" in result

    # 5. Anthropic keys (sk-ant-...)
    def test_anthropic_key_redacted(self):
        text = "ANTHROPIC_API_KEY=sk-ant-api03-abc123def456ghi789jkl012"
        result = redact(text, level="basic")
        assert "sk-ant-api03-abc123def456ghi789jkl012" not in result
        assert "[REDACTED]" in result

    # 6. Slack tokens (xoxb-...)
    def test_slack_token_redacted(self):
        text = "SLACK_TOKEN=xoxb-123-456-abcdef"
        result = redact(text, level="basic")
        assert "xoxb-123-456-abcdef" not in result
        assert "[REDACTED]" in result

    # 7. Stripe keys (sk_live_...)
    def test_stripe_key_redacted(self):
        text = "stripe_key: sk_live_abc1234567890"
        result = redact(text, level="basic")
        assert "sk_live_abc1234567890" not in result
        assert "[REDACTED]" in result

    # 8. Google API keys (AIzaSy...)
    def test_google_api_key_redacted(self):
        text = "GOOGLE_API_KEY=AIzaSyA1234567890abcdefghijklmnopqrstuv"
        result = redact(text, level="basic")
        assert "AIzaSyA1234567890abcdefghijklmnopqrstuv" not in result
        assert "[REDACTED]" in result

    # 9. Shell export (export VAR_KEY=value)
    def test_shell_export_value_redacted(self):
        text = "export MY_API_KEY=secret123"
        result = redact(text, level="basic")
        assert "secret123" not in result
        assert "[REDACTED]" in result
        # The variable name and export keyword should remain
        assert "export" in result
        assert "MY_API_KEY" in result

    # 10. Config password (password=value)
    def test_config_password_redacted(self):
        text = "password=hunter2"
        result = redact(text, level="basic")
        assert "hunter2" not in result
        assert "[REDACTED]" in result
        # The key name should remain
        assert "password=" in result

    # 11. Connection strings (postgres://user:pass@host)
    def test_connection_string_password_redacted(self):
        text = "DATABASE_URL=postgres://admin:s3cret@db:5432/mydb"
        result = redact(text, level="basic")
        assert "s3cret" not in result
        assert "[REDACTED]" in result
        # Host and DB name can remain
        assert "db:5432" in result

    # 12. JWT tokens (eyJ...)
    def test_jwt_token_redacted(self):
        jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc123"
        text = f"Authorization: Bearer {jwt}"
        result = redact(text, level="basic")
        assert jwt not in result
        assert "[REDACTED]" in result

    # 13. PEM private keys
    def test_pem_private_key_redacted(self):
        text = (
            "-----BEGIN RSA PRIVATE KEY-----\n"
            "MIIEpAIBAAKCAQEA...\n"
            "-----END RSA PRIVATE KEY-----"
        )
        result = redact(text, level="basic")
        assert "MIIEpAIBAAKCAQEA" not in result
        assert "[REDACTED]" in result

    # 14. Non-secret text is unchanged
    def test_nonsecret_text_unchanged(self):
        text = "git status"
        result = redact(text, level="basic")
        assert result == "git status"

    def test_ordinary_commands_unchanged(self):
        """Ensure common shell commands pass through without modification."""
        commands = [
            "ls -la",
            "cd /home/user",
            "python3 main.py",
            "docker compose up -d",
            "grep -r TODO .",
        ]
        for cmd in commands:
            assert redact(cmd, level="basic") == cmd

    def test_multiple_secrets_in_one_text(self):
        """When text contains several secrets, all are redacted."""
        text = (
            "export API_KEY=sk-proj-abc123def456ghi789jkl012mno345\n"
            "export AWS_KEY=AKIAIOSFODNN7EXAMPLE\n"
            "password=hunter2"
        )
        result = redact(text, level="basic")
        assert "sk-proj-abc123def456ghi789jkl012mno345" not in result
        assert "AKIAIOSFODNN7EXAMPLE" not in result
        assert "hunter2" not in result
        assert result.count("[REDACTED]") >= 3


# ---------------------------------------------------------------------------
# T021: Aggressive redaction patterns (FR-010)
# ---------------------------------------------------------------------------


class TestAggressiveRedactionPatterns:
    """Tests for redact(text, level="aggressive") — additional patterns."""

    # 1. Hex string > 32 chars
    def test_long_hex_string_redacted(self):
        # 36-char hex string — should be redacted in aggressive mode
        hex_str = "aabbccdd11223344556677889900aabbcc11"
        assert len(hex_str) == 36
        text = f"token={hex_str}"
        result = redact(text, level="aggressive")
        assert hex_str not in result
        assert "[REDACTED]" in result

    # 2. 40-char hex (git SHA1) is NOT redacted — false positive protection
    def test_git_sha1_not_redacted(self):
        sha1 = "a" * 40  # 40-char hex string resembling a git SHA1
        text = f"commit {sha1}"
        result = redact(text, level="aggressive")
        assert sha1 in result

    # 3. 64-char hex (SHA256) is NOT redacted — false positive protection
    def test_sha256_not_redacted(self):
        sha256 = "a" * 64  # 64-char hex string resembling a SHA256 digest
        text = f"sha256:{sha256}"
        result = redact(text, level="aggressive")
        assert sha256 in result

    # 4. Base64 blob > 40 chars near a sensitive keyword — redacted
    def test_base64_near_keyword_redacted(self):
        b64 = "SGVsbG8gV29ybGQhIFRoaXMgaXMgYSBiYXNlNjQgdGVzdA=="
        assert len(b64) > 40
        text = f"api_key: {b64}"
        result = redact(text, level="aggressive")
        assert b64 not in result
        assert "[REDACTED]" in result

    # 5. Base64 blob WITHOUT sensitive keyword — NOT redacted
    def test_base64_without_keyword_not_redacted(self):
        b64 = "SGVsbG8gV29ybGQhIFRoaXMgaXMgYSBiYXNlNjQgdGVzdA=="
        text = f"data: {b64}"
        result = redact(text, level="aggressive")
        assert b64 in result

    # 6. Basic patterns still work in aggressive mode
    def test_basic_patterns_work_in_aggressive_mode(self):
        text = "key=sk-proj-abc123def456ghi789jkl012mno345"
        result = redact(text, level="aggressive")
        assert "sk-proj-abc123def456ghi789jkl012mno345" not in result
        assert "[REDACTED]" in result

    def test_aws_key_in_aggressive_mode(self):
        text = "AKIAIOSFODNN7EXAMPLE"
        result = redact(text, level="aggressive")
        assert "AKIAIOSFODNN7EXAMPLE" not in result
        assert "[REDACTED]" in result

    def test_password_in_aggressive_mode(self):
        text = "password=supersecret"
        result = redact(text, level="aggressive")
        assert "supersecret" not in result
        assert "[REDACTED]" in result

    def test_hex_at_boundary_32_chars_not_redacted(self):
        """Hex string exactly 32 chars should NOT be redacted (boundary: >32 required)."""
        hex_32 = "aabbccdd11223344556677889900aabb"
        assert len(hex_32) == 32
        text = f"hash={hex_32}"
        result = redact(text, level="aggressive")
        assert hex_32 in result

    def test_hex_33_chars_redacted(self):
        """Hex string at 33 chars (just over boundary) should be redacted."""
        hex_33 = "aabbccdd11223344556677889900aabbc"
        assert len(hex_33) == 33
        text = f"value={hex_33}"
        result = redact(text, level="aggressive")
        assert hex_33 not in result
        assert "[REDACTED]" in result

    def test_short_hex_not_redacted_in_aggressive(self):
        """Short hex strings (e.g., color codes, short hashes) should not be touched."""
        text = "color=#ff5733 and short hash abc123"
        result = redact(text, level="aggressive")
        assert "ff5733" in result
        assert "abc123" in result

    def test_nonsecret_text_unchanged_aggressive(self):
        """Plain text should be unchanged even in aggressive mode."""
        text = "git status"
        result = redact(text, level="aggressive")
        assert result == "git status"


# ---------------------------------------------------------------------------
# T022: redact_context() tests
# ---------------------------------------------------------------------------


class TestRedactContext:
    """Tests for redact_context(items, level) which processes context item dicts."""

    def _make_item(self, content, item_type="history", time=None):
        """Helper to build a context item dict."""
        return {
            "type": item_type,
            "content": content,
            "time": time or "2026-02-22T10:30:00+00:00",
        }

    # 1. Items with secrets have their content redacted
    def test_items_are_redacted(self):
        items = [
            self._make_item("export MY_API_KEY=secret123"),
            self._make_item("AKIAIOSFODNN7EXAMPLE"),
            self._make_item("password=hunter2"),
        ]
        result = redact_context(items, level="basic")

        assert len(result) == 3
        assert "secret123" not in result[0]["content"]
        assert "[REDACTED]" in result[0]["content"]
        assert "AKIAIOSFODNN7EXAMPLE" not in result[1]["content"]
        assert "[REDACTED]" in result[1]["content"]
        assert "hunter2" not in result[2]["content"]
        assert "[REDACTED]" in result[2]["content"]

    # 2. Items whose entire content is a secret are preserved with [REDACTED]
    def test_fully_redacted_item_preserved(self):
        """If an item's entire content is a secret, the item is kept with '[REDACTED]'."""
        items = [
            self._make_item("sk-proj-abc123def456ghi789jkl012mno345"),
        ]
        result = redact_context(items, level="basic")

        # Item must NOT be dropped
        assert len(result) == 1
        assert result[0]["content"] == "[REDACTED]"
        # Metadata preserved
        assert result[0]["type"] == "history"
        assert result[0]["time"] == "2026-02-22T10:30:00+00:00"

    # 3. Empty items are preserved with [REDACTED] content
    def test_empty_content_item_preserved(self):
        """Per data-model: items with empty content after redaction preserved as [REDACTED]."""
        items = [
            self._make_item("AKIAIOSFODNN7EXAMPLE"),
        ]
        result = redact_context(items, level="basic")

        # The item should still exist, not be dropped
        assert len(result) == 1
        # Content should be [REDACTED], not empty
        assert result[0]["content"] == "[REDACTED]"
        assert result[0]["type"] == "history"

    # 4. Non-secret items pass through unchanged
    def test_nonsecret_items_unchanged(self):
        items = [
            self._make_item("git status"),
            self._make_item("ls -la"),
            self._make_item("docker ps"),
        ]
        result = redact_context(items, level="basic")

        assert len(result) == 3
        assert result[0]["content"] == "git status"
        assert result[1]["content"] == "ls -la"
        assert result[2]["content"] == "docker ps"

    # 5. Mixed items: some redacted, some not
    def test_mixed_items(self):
        items = [
            self._make_item("git status"),
            self._make_item("export DB_SECRET=mysecretpassword"),
            self._make_item("ls -la"),
        ]
        result = redact_context(items, level="basic")

        assert len(result) == 3
        assert result[0]["content"] == "git status"
        assert "mysecretpassword" not in result[1]["content"]
        assert "[REDACTED]" in result[1]["content"]
        assert result[2]["content"] == "ls -la"

    # 6. redact_context always redacts (--no-redact is handled at the caller)
    def test_redact_context_always_redacts(self):
        """redact_context itself always applies redaction.
        The --no-redact bypass is handled at the caller level, not here."""
        items = [
            self._make_item("password=hunter2"),
        ]
        result = redact_context(items, level="basic")

        assert "hunter2" not in result[0]["content"]
        assert "[REDACTED]" in result[0]["content"]

    # 7. Return type and structure
    def test_return_type_is_list_of_dicts(self):
        items = [
            self._make_item("git log"),
            self._make_item("sk-proj-abc123def456ghi789jkl012mno345"),
        ]
        result = redact_context(items, level="basic")

        assert isinstance(result, list)
        for item in result:
            assert isinstance(item, dict)
            assert "type" in item
            assert "content" in item
            assert "time" in item

    # 8. Original items are not mutated
    def test_original_items_not_mutated(self):
        items = [
            self._make_item("password=hunter2"),
        ]
        original_content = items[0]["content"]
        redact_context(items, level="basic")

        # The original dict should not have been changed in-place
        assert items[0]["content"] == original_content

    # 9. Empty list input
    def test_empty_list_returns_empty(self):
        result = redact_context([], level="basic")
        assert result == []

    # 10. Aggressive level propagates to items
    def test_aggressive_level_applied_to_items(self):
        hex_str = "aabbccdd11223344556677889900aabbcc11"
        items = [
            self._make_item(f"token={hex_str}"),
        ]
        result = redact_context(items, level="aggressive")

        assert hex_str not in result[0]["content"]
        assert "[REDACTED]" in result[0]["content"]

    # 11. Stdin-type items are also redacted
    def test_stdin_items_redacted(self):
        items = [
            self._make_item(
                "password=hunter2",
                item_type="stdin",
                time="2026-02-22T10:32:00+00:00",
            ),
        ]
        result = redact_context(items, level="basic")

        assert len(result) == 1
        assert result[0]["type"] == "stdin"
        assert "hunter2" not in result[0]["content"]
        assert "[REDACTED]" in result[0]["content"]

    # 12. Multiple fully-redacted items all preserved
    def test_multiple_fully_redacted_items_preserved(self):
        items = [
            self._make_item("AKIAIOSFODNN7EXAMPLE"),
            self._make_item("sk-proj-abc123def456ghi789jkl012mno345"),
            self._make_item("ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghij"),
        ]
        result = redact_context(items, level="basic")

        # All three items must be preserved, none dropped
        assert len(result) == 3
        for item in result:
            assert item["content"] == "[REDACTED]"


# ---------------------------------------------------------------------------
# T031: Redaction of stdout/stderr in rich history items (US2)
# ---------------------------------------------------------------------------


class TestRedactStdoutStderr:
    """Tests for redacting secrets in stdout/stderr content of history items."""

    def test_api_key_in_stderr_redacted(self):
        """API key appearing in command stderr output is redacted."""
        items = [{
            "type": "history",
            "command": "pip install foo",
            "content": "stderr: error: sk-proj-abc123def456ghi789jkl012mno345",
            "time": "26-02-22-15:00:00",
            "exit_code": 1,
        }]
        result = redact_context(items, level="basic")
        assert "sk-proj-abc123def456ghi789jkl012mno345" not in result[0]["content"]
        assert "[REDACTED]" in result[0]["content"]

    def test_password_in_stdout_redacted(self):
        """Config password in stdout is redacted."""
        items = [{
            "type": "history",
            "command": "cat config.ini",
            "content": "stdout: password=hunter2\nstderr: ",
            "time": "26-02-22-15:00:00",
            "exit_code": 0,
        }]
        result = redact_context(items, level="basic")
        assert "hunter2" not in result[0]["content"]
        assert "[REDACTED]" in result[0]["content"]

    def test_command_field_with_secret_redacted(self):
        """Secret in command field (e.g. inline password) is redacted."""
        items = [{
            "type": "history",
            "command": "export MY_API_KEY=supersecret123",
            "content": "stdout: done",
            "time": "26-02-22-15:00:00",
            "exit_code": 0,
        }]
        result = redact_context(items, level="basic")
        assert "supersecret123" not in result[0]["command"]
        assert "[REDACTED]" in result[0]["command"]
        # Content should remain intact (no secrets there)
        assert result[0]["content"] == "stdout: done"

    def test_secrets_in_both_content_and_command_redacted(self):
        """Secrets in both content and command fields are redacted."""
        items = [{
            "type": "history",
            "command": "curl -H 'Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc123'",
            "content": "stderr: AKIAIOSFODNN7EXAMPLE leaked",
            "time": "26-02-22-15:00:00",
            "exit_code": 1,
        }]
        result = redact_context(items, level="basic")
        assert "eyJhbGciOiJIUzI1NiJ9" not in result[0]["command"]
        assert "AKIAIOSFODNN7EXAMPLE" not in result[0]["content"]

    def test_nonsecret_stdout_stderr_unchanged(self):
        """Normal stdout/stderr content passes through unchanged."""
        items = [{
            "type": "history",
            "command": "git status",
            "content": "stdout: On branch main\nstderr: ",
            "time": "26-02-22-15:00:00",
            "exit_code": 0,
        }]
        result = redact_context(items, level="basic")
        assert result[0]["content"] == "stdout: On branch main\nstderr: "
        assert result[0]["command"] == "git status"

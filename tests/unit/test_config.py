import json
from hey_cli.config import load_config, save_config, run_config, run_context_config


def test_load_config_existing(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({"api_key": "sk-test", "model": "gpt-4o"}))
    result = load_config(str(config_file))
    assert result == {"api_key": "sk-test", "model": "gpt-4o"}


def test_load_config_missing_file(tmp_path):
    config_file = tmp_path / "nonexistent.json"
    result = load_config(str(config_file))
    assert result == {}


def test_load_config_corrupt_json(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text("not valid json{{{")
    result = load_config(str(config_file))
    assert result == {}


def test_save_config_creates_directory_and_file(tmp_path):
    config_file = tmp_path / "subdir" / "config.json"
    save_config({"api_key": "sk-new", "model": "gpt-4o"}, str(config_file))
    assert config_file.exists()
    data = json.loads(config_file.read_text())
    assert data["api_key"] == "sk-new"
    assert data["model"] == "gpt-4o"


def test_save_config_overwrites_existing(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({"api_key": "old", "model": "old"}))
    save_config({"api_key": "new", "model": "gpt-4o-mini"}, str(config_file))
    data = json.loads(config_file.read_text())
    assert data["api_key"] == "new"
    assert data["model"] == "gpt-4o-mini"


# --- US3: Interactive config tests ---


def test_run_config_new_file(monkeypatch, tmp_path, capsys):
    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    inputs = iter(["sk-abc123", "gpt-4o-mini"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

    run_config()

    data = json.loads((tmp_path / "config.json").read_text())
    assert data["api_key"] == "sk-abc123"
    assert data["model"] == "gpt-4o-mini"
    captured = capsys.readouterr()
    assert "saved" in captured.err.lower() or "saved" in captured.out.lower()


def test_run_config_update_existing(monkeypatch, tmp_path, capsys):
    config_path = str(tmp_path / "config.json")
    (tmp_path / "config.json").write_text(
        json.dumps({"api_key": "sk-old", "model": "gpt-4o"})
    )
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    # Press enter to keep current values
    inputs = iter(["", ""])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

    run_config()

    data = json.loads((tmp_path / "config.json").read_text())
    assert data["api_key"] == "sk-old"
    assert data["model"] == "gpt-4o"


def test_run_config_writes_valid_json(monkeypatch, tmp_path):
    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    inputs = iter(["sk-newkey", "gpt-4o"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

    run_config()

    data = json.loads((tmp_path / "config.json").read_text())
    assert "api_key" in data
    assert "model" in data


# --- T014: Tests for run_context_config() (US2) ---


class TestRunContextConfig:
    """Tests for interactive context configuration via run_context_config()."""

    def _existing_config(self):
        """Return a config dict with existing context settings."""
        return {
            "api_key": "sk-test",
            "model": "gpt-4o",
            "context": {
                "history_limit": 20,
                "mode": "auto",
                "redact": True,
                "redact_level": "basic",
            },
        }

    def test_default_values_shown_in_prompts(self, monkeypatch, tmp_path):
        """Interactive prompts must display current config values as defaults."""
        config_path = tmp_path / "config.json"
        config_path.write_text(json.dumps(self._existing_config()))

        captured_prompts = []

        def fake_input(prompt=""):
            captured_prompts.append(prompt)
            return ""  # press Enter for all prompts

        monkeypatch.setattr("builtins.input", fake_input)

        run_context_config(path=str(config_path))

        prompt_text = " ".join(captured_prompts)
        # Current defaults should appear somewhere in the prompts
        assert "20" in prompt_text, "history_limit default (20) not shown"
        assert "auto" in prompt_text, "mode default (auto) not shown"
        assert "true" in prompt_text.lower(), "redact default (true) not shown"
        assert "basic" in prompt_text, "redact_level default (basic) not shown"

    def test_valid_input_updates_config(self, monkeypatch, tmp_path):
        """Providing valid values should update the saved config."""
        config_path = tmp_path / "config.json"
        config_path.write_text(json.dumps(self._existing_config()))

        inputs = iter(["50", "history", "false", "aggressive"])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

        run_context_config(path=str(config_path))

        data = json.loads(config_path.read_text())
        assert data["context"]["history_limit"] == 50
        assert data["context"]["mode"] == "history"
        assert data["context"]["redact"] is False
        assert data["context"]["redact_level"] == "aggressive"

    def test_enter_preserves_existing_values(self, monkeypatch, tmp_path):
        """Pressing Enter (empty input) should keep existing values."""
        config_path = tmp_path / "config.json"
        existing = self._existing_config()
        config_path.write_text(json.dumps(existing))

        # All empty inputs — press Enter four times
        inputs = iter(["", "", "", ""])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

        run_context_config(path=str(config_path))

        data = json.loads(config_path.read_text())
        assert data["context"]["history_limit"] == 20
        assert data["context"]["mode"] == "auto"
        assert data["context"]["redact"] is True
        assert data["context"]["redact_level"] == "basic"

    def test_invalid_history_limit_rejected(self, monkeypatch, tmp_path):
        """Invalid history_limit (non-integer) must be rejected with retry."""
        config_path = tmp_path / "config.json"
        config_path.write_text(json.dumps(self._existing_config()))

        captured_prompts = []

        # First input "abc" (invalid), then "10" (valid), rest are defaults
        responses = iter(["abc", "10", "auto", "true", "basic"])

        def fake_input(prompt=""):
            captured_prompts.append(prompt)
            return next(responses)

        monkeypatch.setattr("builtins.input", fake_input)

        run_context_config(path=str(config_path))

        data = json.loads(config_path.read_text())
        assert data["context"]["history_limit"] == 10

        # Should have been prompted more than 4 times (retry for invalid input)
        assert len(captured_prompts) > 4, (
            "Expected retry prompt for invalid history_limit"
        )

    def test_invalid_mode_rejected(self, monkeypatch, tmp_path):
        """Invalid mode value must be rejected with retry."""
        config_path = tmp_path / "config.json"
        config_path.write_text(json.dumps(self._existing_config()))

        captured_prompts = []

        # First "invalid" (bad), then "auto" (valid), rest are defaults
        responses = iter(["20", "invalid", "auto", "true", "basic"])

        def fake_input(prompt=""):
            captured_prompts.append(prompt)
            return next(responses)

        monkeypatch.setattr("builtins.input", fake_input)

        run_context_config(path=str(config_path))

        data = json.loads(config_path.read_text())
        assert data["context"]["mode"] == "auto"

        # Should have been prompted more than 4 times (retry for invalid mode)
        assert len(captured_prompts) > 4, (
            "Expected retry prompt for invalid mode"
        )

    def test_settings_saved_under_context_key(self, monkeypatch, tmp_path):
        """All context settings must be saved under config['context'] key."""
        config_path = tmp_path / "config.json"
        # Start with a config that has NO context section
        config_path.write_text(
            json.dumps({"api_key": "sk-test", "model": "gpt-4o"})
        )

        inputs = iter(["30", "stdin", "false", "aggressive"])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

        run_context_config(path=str(config_path))

        data = json.loads(config_path.read_text())
        assert "context" in data, "Config must have a 'context' key"
        ctx = data["context"]

        # All four sub-keys must be present
        assert "history_limit" in ctx
        assert "mode" in ctx
        assert "redact" in ctx
        assert "redact_level" in ctx

        # Verify types
        assert isinstance(ctx["history_limit"], int)
        assert isinstance(ctx["mode"], str)
        assert isinstance(ctx["redact"], bool)
        assert isinstance(ctx["redact_level"], str)

        # Verify values
        assert ctx["history_limit"] == 30
        assert ctx["mode"] == "stdin"
        assert ctx["redact"] is False
        assert ctx["redact_level"] == "aggressive"

        # Existing top-level keys should be preserved
        assert data["api_key"] == "sk-test"
        assert data["model"] == "gpt-4o"

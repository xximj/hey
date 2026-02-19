import json
from hey_cli.config import load_config, save_config, run_config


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

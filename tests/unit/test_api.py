from unittest.mock import MagicMock, patch
from hey_cli.api import ask


def _make_completion(content):
    choice = MagicMock()
    choice.message.content = content
    completion = MagicMock()
    completion.choices = [choice]
    return completion


@patch("hey_cli.api.OpenAI")
def test_ask_returns_answer(mock_openai_cls):
    client = MagicMock()
    mock_openai_cls.return_value = client
    client.chat.completions.create.return_value = _make_completion("42")

    config = {"api_key": "sk-test", "model": "gpt-4o"}
    messages = [{"role": "user", "content": "what is 2+2"}]
    result = ask(config, messages)
    assert result == "42"
    client.chat.completions.create.assert_called_once_with(
        model="gpt-4o", messages=messages
    )


@patch("hey_cli.api.OpenAI")
def test_ask_empty_response(mock_openai_cls):
    client = MagicMock()
    mock_openai_cls.return_value = client
    choice = MagicMock()
    choice.message.content = None
    completion = MagicMock()
    completion.choices = [choice]
    client.chat.completions.create.return_value = completion

    config = {"api_key": "sk-test", "model": "gpt-4o"}
    messages = [{"role": "user", "content": "hello"}]
    result = ask(config, messages)
    assert result is None


@patch("hey_cli.api.OpenAI")
def test_ask_no_choices(mock_openai_cls):
    client = MagicMock()
    mock_openai_cls.return_value = client
    completion = MagicMock()
    completion.choices = []
    client.chat.completions.create.return_value = completion

    config = {"api_key": "sk-test", "model": "gpt-4o"}
    messages = [{"role": "user", "content": "hello"}]
    result = ask(config, messages)
    assert result is None

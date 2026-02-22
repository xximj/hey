import io
from unittest.mock import MagicMock
from hey_cli.render import _use_ansi, _inline, render

_BOLD = "\x1b[1m"
_DIM = "\x1b[2m"
_REVERSE = "\x1b[7m"
_RESET = "\x1b[0m"


# --- T002: _use_ansi tests ---


def test_use_ansi_true_for_tty():
    stream = MagicMock()
    stream.isatty.return_value = True
    assert _use_ansi(stream) is True


def test_use_ansi_false_for_pipe():
    stream = MagicMock()
    stream.isatty.return_value = False
    assert _use_ansi(stream) is False


def test_use_ansi_no_color(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    stream = MagicMock()
    stream.isatty.return_value = True
    assert _use_ansi(stream) is False


def test_use_ansi_force_color(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("FORCE_COLOR", "1")
    stream = MagicMock()
    stream.isatty.return_value = False
    assert _use_ansi(stream) is True


def test_use_ansi_stringio():
    stream = io.StringIO()
    assert _use_ansi(stream) is False


# --- T003: _inline tests ---


def test_inline_bold():
    result = _inline("this is **bold** text", True)
    assert f"{_BOLD}bold{_RESET}" in result
    assert "**" not in result


def test_inline_italic():
    result = _inline("this is *italic* text", True)
    assert result == "this is *italic* text"
    assert "\x1b" not in result


def test_bold_and_italic_coexistence():
    result = _inline("**bold** and *italic*", True)
    assert f"{_BOLD}bold{_RESET}" in result
    assert "*italic*" in result
    assert "\x1b[3m" not in result


def test_inline_code():
    result = _inline("run `ls -la` now", True)
    assert f"{_REVERSE}ls -la{_RESET}" in result
    assert "`" not in result


def test_inline_plain_passthrough():
    result = _inline("just plain text", True)
    assert result == "just plain text"


def test_inline_unclosed_bold():
    result = _inline("this is **unclosed", True)
    assert result == "this is **unclosed"


def test_inline_no_ansi():
    result = _inline("this is **bold** text", False)
    assert "bold" in result
    assert "**" not in result
    assert "\x1b" not in result


# --- T006: Heading tests ---


def test_heading_h1(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("# Main Title")
    lines = result.split("\n")
    assert _BOLD in lines[0]
    assert "# Main Title" in result
    assert "═" * len("# Main Title") == lines[1]


def test_heading_h2(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("## Sub Heading")
    lines = result.split("\n")
    assert _BOLD in lines[0]
    assert "## Sub Heading" in result
    assert "─" * len("## Sub Heading") == lines[1]


def test_heading_h3(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("### Third Level")
    lines = result.split("\n")
    assert _BOLD in lines[0]
    assert "### Third Level" in result
    assert "─" * len("### Third Level") == lines[1]


def test_heading_no_blank_line_before(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("Some text\n## Heading")
    lines = result.split("\n")
    # First line is body text, second is heading (no blank line between)
    assert lines[0] == "Some text"
    heading_idx = next(i for i, line in enumerate(lines) if "Heading" in line)
    assert heading_idx == 1
    # Underline follows heading
    assert "─" in lines[2]


def test_heading_first_line_no_leading_blank(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("# First Line Heading")
    lines = result.split("\n")
    assert "# First Line Heading" in lines[0]
    assert lines[1] == "═" * len("# First Line Heading")


def test_heading_consecutive_each_get_underline(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("# Title\n## Subtitle")
    lines = result.split("\n")
    assert "# Title" in lines[0]
    assert lines[1] == "═" * len("# Title")
    assert "## Subtitle" in lines[2]
    assert lines[3] == "─" * len("## Subtitle")


def test_heading_h4_single_line_underline(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("#### Note")
    lines = result.split("\n")
    assert "#### Note" in lines[0]
    assert lines[1] == "─" * len("#### Note")


def test_heading_underline_length_matches_text(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("# Getting Started")
    lines = result.split("\n")
    expected_len = len("# Getting Started")
    assert len(lines[1]) == expected_len
    assert lines[1] == "═" * expected_len


def test_heading_piped_no_ansi(monkeypatch):
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr("sys.stdout", io.StringIO())
    result = render("# Piped Heading")
    lines = result.split("\n")
    assert lines[0] == "# Piped Heading"
    assert lines[1] == "═" * len("# Piped Heading")
    assert "\x1b" not in result


def test_heading_with_inline_bold(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("## **Bold** Heading")
    assert "Bold" in result
    assert "**" not in result


# --- T007: Plain text passthrough ---


def test_plain_text_unchanged(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("Just some plain text here.")
    assert result == "Just some plain text here."


def test_empty_string():
    result = render("")
    assert result == ""


def test_none_input():
    result = render(None)
    assert result is None


# --- T010: Fenced code block tests ---


def test_code_block_fence_removed(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    text = "```\nprint('hello')\n```"
    result = render(text)
    assert "```" not in result
    assert "print('hello')" in result


def test_code_block_has_border(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    text = "```\ncode line\n```"
    result = render(text)
    assert "\u2502" in result  # │ character


def test_code_block_language_tag_stripped(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    text = "```python\nprint('hello')\n```"
    result = render(text)
    assert "python" not in result
    assert "print('hello')" in result


def test_code_block_preserves_whitespace(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    text = "```\n    indented\n```"
    result = render(text)
    assert "    indented" in result


def test_code_block_no_markdown_inside(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    text = "```\n**not bold** and `not code`\n```"
    result = render(text)
    assert "**not bold**" in result
    assert "`not code`" in result


def test_code_block_piped_no_ansi(monkeypatch):
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    # Without FORCE_COLOR and with non-tty, should have no ANSI
    monkeypatch.setattr("sys.stdout", io.StringIO())
    text = "```\ncode\n```"
    result = render(text)
    assert "\x1b" not in result
    assert "code" in result


# --- T011: Inline code tests ---


def test_inline_code_reverse(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("Use `git status` to check")
    assert _REVERSE in result
    assert "git status" in result
    assert "`" not in result.replace(_REVERSE, "").replace(_RESET, "")


def test_inline_code_in_sentence(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("Run `ls` and then `pwd`")
    assert result.count(_REVERSE) == 2


# --- T014: List tests ---


def test_unordered_list_bullet(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("- First item\n- Second item")
    assert "\u2022" in result  # • character
    assert "First item" in result
    assert "Second item" in result


def test_ordered_list_indent(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("1. First\n2. Second")
    assert "1." in result
    assert "2." in result
    assert "First" in result


def test_list_with_inline_formatting(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("- **bold item**")
    assert _BOLD in result
    assert "bold item" in result


# --- T015: Horizontal rule tests ---


def test_horizontal_rule_dashes(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("---")
    assert "\u2500" * 40 in result


def test_horizontal_rule_stars(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("***")
    assert "\u2500" * 40 in result


def test_horizontal_rule_underscores(monkeypatch):
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    result = render("___")
    assert "\u2500" * 40 in result

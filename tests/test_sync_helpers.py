"""Tests for sync.py helper functions"""

from datetime import datetime

# Import helper functions from sync module
from obsidian_vault_sync.sync import (
    _parse_ts as parse_ts,
)
from obsidian_vault_sync.sync import (
    _render_asst as render_asst,
)
from obsidian_vault_sync.sync import (
    _render_user as render_user,
)
from obsidian_vault_sync.sync import (
    _sanitize as sanitize,
)
from obsidian_vault_sync.sync import (
    _short as short,
)
from obsidian_vault_sync.sync import (
    _strip_noise as strip_noise,
)
from obsidian_vault_sync.sync import (
    _tool_summary as tool_summary,
)


class TestSanitize:
    """Test sanitize function"""

    def test_sanitize_basic(self):
        """Test basic filename sanitization"""
        assert sanitize("hello world") == "hello world"
        assert sanitize("test file") == "test file"

    def test_sanitize_removes_invalid_chars(self):
        """Test removal of invalid filename characters"""
        assert sanitize("test/file") == "test file"
        assert sanitize("test\\file") == "test file"
        assert sanitize("test:file") == "test file"
        assert sanitize("test*file") == "test file"
        assert sanitize("test?file") == "test file"
        assert sanitize('test"file') == "test file"
        assert sanitize("test<file>") == "test file"
        assert sanitize("test|file") == "test file"

    def test_sanitize_brackets(self):
        """Test bracket conversion"""
        assert sanitize("test[bracket]") == "test(bracket)"

    def test_sanitize_whitespace(self):
        """Test whitespace normalization"""
        assert sanitize("test  \t  file") == "test file"
        assert sanitize("test\n\rfile") == "test file"
        assert sanitize("  test  ") == "test"

    def test_sanitize_max_length(self):
        """Test maximum length truncation"""
        long_name = "a" * 100
        result = sanitize(long_name, maxlen=70)
        assert len(result) == 70
        assert result == "a" * 70

    def test_sanitize_empty_returns_untitled(self):
        """Test that empty string returns 'Untitled'"""
        assert sanitize("") == "Untitled"
        assert sanitize("   ") == "Untitled"
        assert sanitize(None) == "Untitled"


class TestStripNoise:
    """Test strip_noise function"""

    def test_strip_noise_removes_system_tags(self):
        """Test removal of system tags"""
        text = "Hello <system-reminder>ignore this</system-reminder> world"
        assert strip_noise(text) == "Hello  world"

    def test_strip_noise_removes_command_tags(self):
        """Test removal of command tags"""
        text = "Text <command-message>cmd</command-message> more"
        assert strip_noise(text) == "Text  more"

    def test_strip_noise_removes_multiple_tags(self):
        """Test removal of multiple different tags"""
        text = """
        Start <system-reminder>rem</system-reminder>
        Middle <command-message>msg</command-message>
        End <local-command-stdout>out</local-command-stdout>
        """
        result = strip_noise(text)
        assert "rem" not in result
        assert "msg" not in result
        assert "out" not in result
        assert "Start" in result
        assert "Middle" in result
        assert "End" in result

    def test_strip_noise_handles_multiline_tags(self):
        """Test handling of multiline tag content"""
        text = "Before <system-reminder>Line1\nLine2\nLine3</system-reminder> After"
        result = strip_noise(text)
        assert "Line1" not in result
        assert "Before" in result
        assert "After" in result

    def test_strip_noise_empty_input(self):
        """Test with empty or None input"""
        assert strip_noise("") == ""
        assert strip_noise(None) == ""


class TestShort:
    """Test short function"""

    def test_short_within_limit(self):
        """Test string within character limit"""
        text = "Hello world"
        assert short(text, n=200) == "Hello world"

    def test_short_exceeds_limit(self):
        """Test string exceeding limit"""
        text = "a" * 300
        result = short(text, n=200)
        assert len(result) == 203  # 200 + "..."
        assert result.endswith("...")

    def test_short_normalizes_whitespace(self):
        """Test whitespace normalization"""
        text = "Hello   \n\t  world"
        assert short(text) == "Hello world"

    def test_short_handles_non_string(self):
        """Test handling of non-string input"""
        data = {"key": "value", "num": 42}
        result = short(data)
        assert "key" in result
        assert "value" in result

    def test_short_default_length(self):
        """Test default length parameter"""
        text = "x" * 250
        result = short(text)
        assert len(result) == 203  # 200 + "..."


class TestToolSummary:
    """Test tool_summary function"""

    def test_tool_summary_with_command(self):
        """Test tool summary with command input"""
        result = tool_summary("Bash", {"command": "ls -la"})
        assert "Bash" in result
        assert "ls -la" in result
        assert "🔧" in result

    def test_tool_summary_with_file_path(self):
        """Test tool summary with file_path input"""
        result = tool_summary("Read", {"file_path": "/path/to/file.txt"})
        assert "Read" in result
        assert "/path/to/file.txt" in result

    def test_tool_summary_with_pattern(self):
        """Test tool summary with pattern input"""
        result = tool_summary("Glob", {"pattern": "*.py"})
        assert "Glob" in result
        assert "*.py" in result

    def test_tool_summary_no_detail(self):
        """Test tool summary without recognized input keys"""
        result = tool_summary("Unknown", {"other": "value"})
        assert "Unknown" in result
        assert "value" not in result

    def test_tool_summary_truncates_long_values(self):
        """Test that long values are truncated"""
        long_command = "x" * 200
        result = tool_summary("Bash", {"command": long_command})
        assert len(result) < 200
        assert "..." in result


class TestRenderUser:
    """Test render_user function"""

    def test_render_user_simple_string(self):
        """Test rendering simple string content"""
        human, md = render_user("Hello, Claude!")
        assert human is True
        assert md == "Hello, Claude!"

    def test_render_user_with_system_noise(self):
        """Test that system noise is stripped"""
        content = "Text <system-reminder>ignore</system-reminder> here"
        human, md = render_user(content)
        assert human is True
        assert "ignore" not in md
        assert "Text" in md
        assert "here" in md

    def test_render_user_list_with_text(self):
        """Test list content with text blocks"""
        content = [
            {"type": "text", "text": "First message"},
            {"type": "text", "text": "Second message"},
        ]
        human, md = render_user(content)
        assert human is True
        assert "First message" in md
        assert "Second message" in md

    def test_render_user_with_tool_result(self):
        """Test list content with tool results"""
        content = [
            {"type": "text", "text": "Run command"},
            {"type": "tool_result", "content": "Command output"},
        ]
        human, md = render_user(content)
        assert human is True
        assert "Run command" in md
        assert "result:" in md
        assert "Command output" in md

    def test_render_user_empty_content(self):
        """Test with empty content"""
        human, md = render_user("")
        assert human is False
        assert md == ""


class TestRenderAsst:
    """Test render_asst function"""

    def test_render_asst_simple_string(self):
        """Test rendering simple string content"""
        md = render_asst("I can help with that.")
        assert md == "I can help with that."

    def test_render_asst_list_with_text(self):
        """Test list content with text blocks"""
        content = [
            {"type": "text", "text": "First response"},
            {"type": "text", "text": "Second response"},
        ]
        md = render_asst(content)
        assert "First response" in md
        assert "Second response" in md

    def test_render_asst_with_tool_use(self):
        """Test list content with tool use"""
        content = [
            {"type": "text", "text": "Let me check that"},
            {"type": "tool_use", "name": "Read", "input": {"file_path": "/test.py"}},
        ]
        md = render_asst(content)
        assert "Let me check that" in md
        assert "Read" in md
        assert "/test.py" in md

    def test_render_asst_empty_blocks(self):
        """Test handling of empty text blocks"""
        content = [
            {"type": "text", "text": ""},
            {"type": "text", "text": "  "},
            {"type": "text", "text": "Valid text"},
        ]
        md = render_asst(content)
        assert md == "Valid text"


class TestParseTimestamp:
    """Test parse_ts function"""

    def test_parse_ts_iso_format(self):
        """Test parsing ISO format timestamp"""
        ts = "2024-01-15T10:30:00Z"
        result = parse_ts(ts)
        assert isinstance(result, datetime)
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_parse_ts_iso_with_timezone(self):
        """Test parsing ISO format with timezone offset"""
        ts = "2024-01-15T10:30:00+05:00"
        result = parse_ts(ts)
        assert isinstance(result, datetime)
        assert result.year == 2024

    def test_parse_ts_unix_milliseconds(self):
        """Test parsing unix timestamp in milliseconds"""
        ts = 1705318200000  # milliseconds
        result = parse_ts(ts)
        assert isinstance(result, datetime)
        assert result.year == 2024

    def test_parse_ts_unix_seconds(self):
        """Test parsing unix timestamp in seconds"""
        ts = 1705318200  # seconds
        result = parse_ts(ts)
        assert isinstance(result, datetime)
        assert result.year == 2024

    def test_parse_ts_float(self):
        """Test parsing float timestamp"""
        ts = 1705318200.5
        result = parse_ts(ts)
        assert isinstance(result, datetime)

    def test_parse_ts_none(self):
        """Test with None input"""
        assert parse_ts(None) is None

    def test_parse_ts_invalid(self):
        """Test with invalid input"""
        assert parse_ts("invalid") is None
        assert parse_ts("not-a-date") is None

#!/usr/bin/env python3
"""Tests for sync.py core conversion logic"""

import json
import pytest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch, MagicMock

# Import core functions from sync module
from obsidian_vault_sync import sync


class TestClassify:
    """Test conversation classification"""

    def setup_method(self):
        """Setup test projects and APP_CONFIG"""
        # APP_CONFIG will be set in individual tests as needed
        pass

    def test_classify_title_match(self, app_config):
        """Test classification based on title keyword"""
        sync.APP_CONFIG = app_config
        result = sync._classify("Python tutorial", "Some body text")
        assert result["label"] == "Python"
        assert result["tag"] == "python"

    def test_classify_body_match(self, app_config):
        """Test classification based on body keyword"""
        sync.APP_CONFIG = app_config
        result = sync._classify("General question", "I need help with django")
        assert result["label"] == "Python"

    def test_classify_title_weighted_higher(self, app_config):
        """Test that title matches are weighted higher than body"""
        sync.APP_CONFIG = app_config
        result = sync._classify("JavaScript question", "I also use python")
        assert result["label"] == "JavaScript"

    def test_classify_multiple_keywords(self, app_config):
        """Test matching multiple keywords"""
        sync.APP_CONFIG = app_config
        result = sync._classify("React and Node project", "")
        assert result["label"] == "JavaScript"

    def test_classify_no_match_returns_misc(self, app_config):
        """Test that no match returns MISC"""
        sync.APP_CONFIG = app_config
        result = sync._classify("Random topic", "No keywords here")
        assert result["label"] == "Misc"
        assert result["hub"] is None

    def test_classify_case_insensitive(self, app_config):
        """Test that matching is case-insensitive"""
        sync.APP_CONFIG = app_config
        result = sync._classify("PYTHON TUTORIAL", "")
        assert result["label"] == "Python"


class TestManifest:
    """Test manifest loading and saving"""

    def test_load_manifest_success(self, tmp_path):
        """Test loading valid manifest"""
        from pathlib import Path
        from obsidian_vault_sync.config import AppConfig

        manifest_file = tmp_path / "manifest.json"
        data = {"session1": {"mtime": 123456, "out": "file.md"}}
        manifest_file.write_text(json.dumps(data))

        sync.APP_CONFIG = AppConfig(
            vault_path_resolved=Path(tmp_path / "vault"),
            conv_dir=Path(tmp_path / "vault" / "conversations"),
            manifest_path=manifest_file
        )
        result = sync._load_manifest()

        assert result == data
        assert "session1" in result

    def test_load_manifest_missing_file(self, tmp_path):
        """Test loading when manifest doesn't exist"""
        from pathlib import Path
        from obsidian_vault_sync.config import AppConfig

        manifest_file = tmp_path / "nonexistent.json"
        sync.APP_CONFIG = AppConfig(
            vault_path_resolved=Path(tmp_path / "vault"),
            conv_dir=Path(tmp_path / "vault" / "conversations"),
            manifest_path=manifest_file
        )

        result = sync._load_manifest()

        assert result == {}

    def test_save_manifest(self, tmp_path):
        """Test saving manifest"""
        from pathlib import Path
        from obsidian_vault_sync.config import AppConfig

        manifest_file = tmp_path / "manifest.json"
        sync.APP_CONFIG = AppConfig(
            vault_path_resolved=Path(tmp_path / "vault"),
            conv_dir=Path(tmp_path / "vault" / "conversations"),
            manifest_path=manifest_file
        )

        data = {"session1": {"mtime": 123456, "out": "file.md"}}
        sync._save_manifest(data)

        assert manifest_file.exists()
        loaded = json.loads(manifest_file.read_text())
        assert loaded == data


class TestWriteNote:
    """Test write_note function"""

    def test_write_note_creates_file(self, tmp_path):
        """Test that write_note creates a markdown file"""
        conv_dir = tmp_path / "conversations"
        turns = [
            ("user", "Hello"),
            ("asst", "Hi there!")
        ]
        proj = {"label": "Test", "hub": "test-hub", "tag": "test"}

        result = sync._write_note(
            turns=turns,
            title="Test Conversation",
            date="2024-01-15",
            ym="2024-01",
            sid="test123",
            proj=proj,
            conv_dir=conv_dir,
            source="claude"
        )

        assert result.exists()
        assert result.suffix == ".md"
        assert "2024-01-15" in result.name
        assert "Test Conversation" in result.name

    def test_write_note_content_structure(self, tmp_path):
        """Test the structure of the generated note"""
        conv_dir = tmp_path / "conversations"
        turns = [
            ("user", "What is Python?"),
            ("asst", "Python is a programming language")
        ]
        proj = {"label": "Python", "hub": "python-hub", "tag": "python"}

        result = sync._write_note(
            turns=turns,
            title="Python Question",
            date="2024-01-15",
            ym="2024-01",
            sid="sess001",
            proj=proj,
            conv_dir=conv_dir,
            source="claude"
        )

        content = result.read_text()

        # Check frontmatter
        assert "---" in content
        assert 'title: "Python Question"' in content
        assert "date: 2024-01-15" in content
        assert "project: Python" in content
        assert "source: claude" in content
        assert "session: sess001" in content
        assert "turns: 2" in content

        # Check content
        assert "# Python Question" in content
        assert "[[python-hub]]" in content
        assert "What is Python?" in content
        assert "Python is a programming language" in content
        assert "## 👤 User" in content
        assert "## 🤖 Claude" in content

    def test_write_note_without_hub(self, tmp_path):
        """Test note writing for project without hub"""
        conv_dir = tmp_path / "conversations"
        turns = [("user", "Test")]
        proj = {"label": "Misc", "hub": None, "tag": "misc"}

        result = sync._write_note(
            turns=turns,
            title="Test",
            date="2024-01-15",
            ym="2024-01",
            sid="test",
            proj=proj,
            conv_dir=conv_dir,
            source="claude"
        )

        content = result.read_text()
        assert "**Project:** Misc" in content

    def test_write_note_copilot_source(self, tmp_path):
        """Test note writing for Copilot source"""
        conv_dir = tmp_path / "conversations"
        turns = [("user", "Test"), ("asst", "Response")]
        proj = {"label": "Test", "hub": None, "tag": "test"}

        result = sync._write_note(
            turns=turns,
            title="Copilot Chat",
            date="2024-01-15",
            ym="2024-01",
            sid="cop001",
            proj=proj,
            conv_dir=conv_dir,
            source="copilot"
        )

        content = result.read_text()
        assert "source: copilot" in content
        assert "## 🤖 Copilot" in content

    def test_write_note_duplicate_handling(self, tmp_path):
        """Test handling of duplicate filenames"""
        conv_dir = tmp_path / "conversations"
        turns = [("user", "Test")]
        proj = {"label": "Test", "hub": None, "tag": "test"}

        # Create first note
        result1 = sync._write_note(
            turns=turns,
            title="Same Title",
            date="2024-01-15",
            ym="2024-01",
            sid="sess001",
            proj=proj,
            conv_dir=conv_dir,
            source="claude"
        )

        # Create second note with same title
        result2 = sync._write_note(
            turns=turns,
            title="Same Title",
            date="2024-01-15",
            ym="2024-01",
            sid="sess002",
            proj=proj,
            conv_dir=conv_dir,
            source="claude"
        )

        # Should create two different files
        assert result1.exists()
        assert result2.exists()
        assert result1 != result2
        assert "sess002" in result2.name or len(result2.name) != len(result1.name)


class TestConvert:
    """Test Claude transcript conversion"""

    def test_convert_basic_transcript(self, tmp_path, app_config):
        """Test converting a basic Claude transcript"""
        sync.APP_CONFIG = app_config

        # Create test transcript
        transcript = tmp_path / "session.jsonl"
        conv_dir = tmp_path / "conversations"

        lines = [
            json.dumps({"type": "ai-title", "aiTitle": "Test Session"}),
            json.dumps({
                "type": "user",
                "timestamp": "2024-01-15T10:00:00Z",
                "message": {"content": "Hello Claude"}
            }),
            json.dumps({
                "type": "assistant",
                "message": {"content": "Hello! How can I help?"}
            })
        ]
        transcript.write_text("\n".join(lines))

        manifest = {}
        result = sync._convert(str(transcript), manifest, conv_dir)

        assert result is not None
        assert result.exists()
        content = result.read_text()
        assert "Test Session" in content
        assert "Hello Claude" in content
        assert "Hello! How can I help?" in content

    def test_convert_skips_unchanged_file(self, tmp_path, app_config):
        """Test that unchanged files are skipped"""
        sync.APP_CONFIG = app_config

        transcript = tmp_path / "session.jsonl"
        conv_dir = tmp_path / "conversations"

        lines = [
            json.dumps({"type": "user", "message": {"content": "Test"}})
        ]
        transcript.write_text("\n".join(lines))

        # First conversion
        manifest = {}
        result1 = sync._convert(str(transcript), manifest, conv_dir)
        assert result1 is not None

        # Second conversion without changes
        result2 = sync._convert(str(transcript), manifest, conv_dir)
        assert result2 is None  # Should skip

    def test_convert_empty_transcript(self, tmp_path):
        """Test converting empty transcript"""
        transcript = tmp_path / "session.jsonl"
        conv_dir = tmp_path / "conversations"
        transcript.write_text("")

        manifest = {}
        result = sync._convert(str(transcript), manifest, conv_dir)

        assert result is None
        assert "session" in manifest
        assert manifest["session"]["out"] == ""

    def test_convert_selective_mode(self, tmp_path):
        """Test selective mode with vault tag"""
        from pathlib import Path
        from obsidian_vault_sync.config import AppConfig

        sync.APP_CONFIG = AppConfig(
            vault_path_resolved=Path(tmp_path / "vault"),
            conv_dir=Path(tmp_path / "vault" / "conversations"),
            manifest_path=Path(tmp_path / "vault" / ".sync" / "manifest.json"),
            selective_mode=True,
            vault_tag="#vault",
            projects=[
                {"label": "Test", "hub": "test-hub", "tag": "test", "kw": ["test"]}
            ]
        )

        transcript = tmp_path / "session.jsonl"
        conv_dir = tmp_path / "conversations"

        # Transcript without vault tag
        lines = [
            json.dumps({"type": "user", "message": {"content": "Regular message"}})
        ]
        transcript.write_text("\n".join(lines))

        manifest = {}
        result = sync._convert(str(transcript), manifest, conv_dir)

        assert result is None  # Should be skipped
        assert manifest["session"].get("skipped") is True


class TestCopilotParsing:
    """Test Copilot file parsing"""

    def test_parse_vscode_export_format(self, tmp_path):
        """Test parsing VS Code chat export format"""
        copilot_file = tmp_path / "chat.json"
        data = {
            "sessionId": "cop001",
            "title": "Test Chat",
            "requests": [
                {
                    "message": {"text": "How do I use Python?"},
                    "timestamp": 1705318200000,
                    "response": {"value": "Python is easy to learn"}
                }
            ]
        }
        copilot_file.write_text(json.dumps(data))

        sid, title, turns, ts = sync._parse_copilot_file(str(copilot_file))

        assert sid == "cop001"
        assert title == "Test Chat"
        assert len(turns) == 2
        assert turns[0] == ("user", "How do I use Python?")
        assert turns[1] == ("asst", "Python is easy to learn")

    def test_parse_message_array_format(self, tmp_path):
        """Test parsing message array format"""
        copilot_file = tmp_path / "chat.json"
        data = [
            {"role": "user", "content": "First message"},
            {"role": "assistant", "content": "First response"},
            {"role": "user", "content": "Second message"}
        ]
        copilot_file.write_text(json.dumps(data))

        sid, title, turns, ts = sync._parse_copilot_file(str(copilot_file))

        assert len(turns) == 3
        assert turns[0] == ("user", "First message")
        assert turns[1] == ("asst", "First response")
        assert turns[2] == ("user", "Second message")


class TestBuildIndex:
    """Test index building"""

    def test_build_index(self, tmp_path):
        """Test building conversation index"""
        from pathlib import Path
        from obsidian_vault_sync.config import AppConfig

        conv_dir = tmp_path / "conversations"
        conv_dir.mkdir(parents=True, exist_ok=True)

        sync.APP_CONFIG = AppConfig(
            vault_path_resolved=Path(tmp_path / "vault"),
            conv_dir=conv_dir,
            manifest_path=Path(tmp_path / "vault" / ".sync" / "manifest.json"),
            projects=[
                {"label": "Python", "hub": "python-hub", "tag": "python", "kw": []},
                {"label": "JavaScript", "hub": "js-hub", "tag": "js", "kw": []}
            ]
        )

        # Create some test notes
        (sync.APP_CONFIG.conv_dir / "2024-01-15 - Python Test.md").touch()
        (sync.APP_CONFIG.conv_dir / "2024-01-16 - JS Test.md").touch()

        manifest = {
            "sess1": {
                "out": str(sync.APP_CONFIG.conv_dir / "2024-01-15 - Python Test.md"),
                "date": "2024-01-15",
                "project": "Python",
                "hub": "python-hub"
            },
            "sess2": {
                "out": str(sync.APP_CONFIG.conv_dir / "2024-01-16 - JS Test.md"),
                "date": "2024-01-16",
                "project": "JavaScript",
                "hub": "js-hub"
            }
        }

        sync._build_index(manifest)

        index_file = sync.APP_CONFIG.conv_dir / "_Index.md"
        assert index_file.exists()

        content = index_file.read_text()
        assert "# 💬 Conversations (2)" in content
        assert "## Python (1)" in content
        assert "## JavaScript (1)" in content
        assert "[[python-hub]]" in content
        assert "[[js-hub]]" in content
        assert "[[2024-01-15 - Python Test]]" in content
        assert "[[2024-01-16 - JS Test]]" in content

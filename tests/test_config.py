#!/usr/bin/env python3
"""Tests for config.py"""

import json
from pathlib import Path

import pytest

from obsidian_vault_sync.config import (
    ConfigError,
    load_full_config,
)
from obsidian_vault_sync.config import (
    _create_default_config as create_default_config,
)
from obsidian_vault_sync.config import (
    _get_config_path as get_config_path,
)
from obsidian_vault_sync.config import (
    _load_config as load_config,
)
from obsidian_vault_sync.config import (
    _parse_claude_projects as parse_claude_projects,
)
from obsidian_vault_sync.config import (
    _validate_config as validate_config,
)
from obsidian_vault_sync.config import (
    _is_valid_obsidian_vault as is_valid_obsidian_vault,
)
from obsidian_vault_sync.config import init_config


class TestConfigPath:
    """Test config file path functions"""

    def test_get_config_path(self):
        """Test that config path is in home directory"""
        config_path = get_config_path()
        assert config_path == Path.home() / ".obsidian_vault_sync.conf"
        assert isinstance(config_path, Path)


class TestDefaultConfig:
    """Test default config creation"""

    def test_create_default_config_creates_file(self, tmp_path, monkeypatch):
        """Test that default config file is created"""
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        result = create_default_config()

        assert result == config_file
        assert config_file.exists()

        # Verify content
        config = json.loads(config_file.read_text())
        assert "vault_path" in config
        assert "conversation_folder" in config
        assert config["format_version"] == 4

    def test_create_default_config_does_not_overwrite(self, tmp_path, monkeypatch):
        """Test that existing config is not overwritten"""
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        # Create existing config with custom value
        custom_config = {"vault_path": "/custom/path", "format_version": 99}
        config_file.write_text(json.dumps(custom_config))

        result = create_default_config()

        # Should return path but not modify file
        assert result == config_file
        config = json.loads(config_file.read_text())
        assert config["vault_path"] == "/custom/path"
        assert config["format_version"] == 99


class TestLoadConfig:
    """Test loading configuration"""

    def test_load_config_success(self, tmp_path, monkeypatch):
        """Test successful config loading"""
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        config_data = {
            "vault_path": str(tmp_path / "vault"),
            "conversation_folder": "conversations",
            "format_version": 4,
        }
        config_file.write_text(json.dumps(config_data))

        config = load_config()

        assert config["vault_path"] == str(tmp_path / "vault")
        assert config["conversation_folder"] == "conversations"
        assert config["format_version"] == 4

    def test_load_config_invalid_json(self, tmp_path, monkeypatch):
        """Test error handling for invalid JSON"""
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        config_file.write_text("{invalid json")

        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "Invalid JSON" in str(exc_info.value)

    def test_load_config_missing_vault_path(self, tmp_path, monkeypatch):
        """Test error when vault_path is missing"""
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        config_file.write_text(json.dumps({"format_version": 4}))

        with pytest.raises(ConfigError) as exc_info:
            load_config()
        assert "vault_path" in str(exc_info.value)


class TestClaudeProjects:
    """Test Claude projects parsing"""

    def test_parse_claude_projects_basic(self, tmp_path):
        """Test basic checkbox parsing"""
        vault = tmp_path / "vault"
        projects_file = vault / "claude-chats" / "CLAUDE_PROJECTS.md"
        projects_file.parent.mkdir(parents=True, exist_ok=True)

        content = """# Claude Projects

- [x] ~/.claude/projects/
- [ ] ~/disabled/project
- [x] /absolute/path/
"""
        projects_file.write_text(content)

        paths, _metadata = parse_claude_projects(vault)

        assert len(paths) == 2
        assert str(Path.home() / ".claude" / "projects") in paths
        assert "/absolute/path" in paths
        assert str(Path.home() / "disabled" / "project") not in paths

    def test_parse_claude_projects_with_metadata(self, tmp_path):
        """Test parsing projects with inline metadata"""
        vault = tmp_path / "vault"
        projects_file = vault / "claude-chats" / "CLAUDE_PROJECTS.md"
        projects_file.parent.mkdir(parents=True, exist_ok=True)

        content = """# Claude Projects

- [x] ~/.claude/projects/ | label: Main Project | hub: main_hub | tag: main | kw: python,api
- [x] ~/work/ | label: Work | tag: work
"""
        projects_file.write_text(content)

        _paths, metadata = parse_claude_projects(vault)

        assert len(metadata) == 2

        # Check first project
        proj1 = metadata[0]
        assert proj1["label"] == "Main Project"
        assert proj1["hub"] == "main_hub"
        assert proj1["tag"] == "main"
        assert proj1["kw"] == ["python", "api"]

        # Check second project
        proj2 = metadata[1]
        assert proj2["label"] == "Work"
        assert proj2["tag"] == "work"
        assert "hub" not in proj2

    def test_parse_claude_projects_ignores_frontmatter(self, tmp_path):
        """Test that frontmatter is ignored"""
        vault = tmp_path / "vault"
        projects_file = vault / "claude-chats" / "CLAUDE_PROJECTS.md"
        projects_file.parent.mkdir(parents=True, exist_ok=True)

        content = """---
title: Projects
---

- [x] ~/.claude/projects/
- [x] /another/path
"""
        projects_file.write_text(content)

        paths, _ = parse_claude_projects(vault)

        assert len(paths) == 2

    def test_parse_claude_projects_ignores_code_blocks(self, tmp_path):
        """Test that code blocks are ignored"""
        vault = tmp_path / "vault"
        projects_file = vault / "claude-chats" / "CLAUDE_PROJECTS.md"
        projects_file.parent.mkdir(parents=True, exist_ok=True)

        content = """# Projects

```
- [x] /fake/path/in/code
```

- [x] ~/.claude/projects/
"""
        projects_file.write_text(content)

        paths, _ = parse_claude_projects(vault)

        assert len(paths) == 1
        assert "/fake/path/in/code" not in paths


class TestValidateConfig:
    """Test configuration validation"""

    def test_validate_config_success(self, tmp_path):
        """Test successful validation"""
        vault = tmp_path / "vault"
        vault.mkdir()

        config = {"vault_path": str(vault)}

        # Should not raise
        validate_config(config)

    def test_validate_config_path_does_not_exist(self, tmp_path):
        """Test error when vault path doesn't exist"""
        config = {"vault_path": str(tmp_path / "nonexistent")}

        with pytest.raises(ConfigError) as exc_info:
            validate_config(config)
        assert "does not exist" in str(exc_info.value)

    def test_validate_config_path_not_directory(self, tmp_path):
        """Test error when vault path is not a directory"""
        file_path = tmp_path / "file.txt"
        file_path.write_text("content")

        config = {"vault_path": str(file_path)}

        with pytest.raises(ConfigError) as exc_info:
            validate_config(config)
        assert "not a directory" in str(exc_info.value)


class TestLoadFullConfig:
    """Test full configuration loading"""

    def test_load_full_config_integration(self, tmp_path, monkeypatch):
        """Test full config loading with all components"""
        # Setup config file
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        vault = tmp_path / "vault"
        vault.mkdir()

        config_data = {
            "vault_path": str(vault),
            "conversation_folder": "chats",
            "format_version": 4,
            "selective_mode": True,
            "vault_tag": "#sync",
        }
        config_file.write_text(json.dumps(config_data))

        # Setup projects file
        projects_file = vault / "claude-chats" / "CLAUDE_PROJECTS.md"
        projects_file.parent.mkdir(parents=True, exist_ok=True)
        projects_file.write_text("- [x] ~/.claude/projects/")

        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        config = load_full_config()

        # Now it returns an AppConfig instance
        assert config.vault_path_resolved == vault
        assert config.conversation_folder == "chats"
        assert config.selective_mode is True
        assert config.vault_tag == "#sync"
        assert len(config.claude_project_paths) >= 1
        assert len(config.project_metadata) >= 0
        assert len(config.projects) >= 0


class TestVaultValidation:
    """Test Obsidian vault validation"""

    def test_is_valid_obsidian_vault_true(self, tmp_path):
        """Test that a directory with .obsidian folder is valid"""
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / ".obsidian").mkdir()

        assert is_valid_obsidian_vault(vault) is True

    def test_is_valid_obsidian_vault_missing_obsidian(self, tmp_path):
        """Test that a directory without .obsidian folder is invalid"""
        vault = tmp_path / "vault"
        vault.mkdir()

        assert is_valid_obsidian_vault(vault) is False

    def test_is_valid_obsidian_vault_not_directory(self, tmp_path):
        """Test that a file is not a valid vault"""
        file_path = tmp_path / "file.txt"
        file_path.write_text("content")

        assert is_valid_obsidian_vault(file_path) is False

    def test_is_valid_obsidian_vault_does_not_exist(self, tmp_path):
        """Test that nonexistent path is not valid"""
        assert is_valid_obsidian_vault(tmp_path / "nonexistent") is False


class TestInteractiveInit:
    """Test interactive configuration initialization"""

    def test_init_config_exits_if_exists(self, tmp_path, monkeypatch, capsys):
        """Test that init_config exits if config already exists (without force)"""
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        config_file.write_text(json.dumps({"vault_path": "/some/path"}))

        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        with pytest.raises(SystemExit) as exc_info:
            init_config(force=False)

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Configuration already exists" in captured.out

    def test_create_default_config_interactive_mode(self, tmp_path, monkeypatch):
        """Test that interactive mode can be triggered"""
        config_file = tmp_path / ".obsidian_vault_sync.conf"
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / ".obsidian").mkdir()

        monkeypatch.setattr("obsidian_vault_sync.config._get_config_path", lambda: config_file)

        # Mock user input: vault path (accept default), conversation folder (accept default), confirm save
        inputs = iter([str(vault), "", "y"])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))

        result = create_default_config(interactive=True)

        assert result == config_file
        assert config_file.exists()

        # Verify content
        config = json.loads(config_file.read_text())
        assert config["vault_path"] == str(vault)
        assert "conversation_folder" in config

#!/usr/bin/env python3
"""
Configuration management for Obsidian Vault Sync

Handles two-tier configuration:
1. ~/.obsidian_vault_sync.conf - Global settings (vault path, etc.)
2. {vault}/claude-chats/CLAUDE_PROJECTS.md - Project paths with checkbox syntax
"""

import json
import os
import re
import sys
from pathlib import Path


# Default configuration template
DEFAULT_CONFIG = {
    "vault_path": str(Path.home() / "Documents" / "obsidian" / "project-notes"),
    "conversation_folder": "claude-chats",
    "format_version": 4,
    "selective_mode": False,
    "vault_tag": "#vault",
    "copilot_dir": None,
    "projects": [
        {
            "label": "Example Project",
            "hub": "project_example",
            "tag": "example",
            "kw": ["example", "test"]
        }
    ]
}

# Default CLAUDE_PROJECTS.md template
CLAUDE_PROJECTS_TEMPLATE = """# Claude Projects

This file controls which Claude project directories are synced to Obsidian.

Use checkboxes to enable/disable projects. Add or remove project paths as needed.
Paths starting with ~ will be expanded.

**Example:**
```
- [x] ~/.claude/projects/               # Enabled (will be synced)
- [ ] ~/other/project/.claude/config/   # Disabled (will be skipped)
```

## Active Projects

- [x] ~/.claude/projects/

## Additional Projects

Add additional project paths below (one per line with checkbox):

"""


class ConfigError(Exception):
    """Configuration error"""


def get_config_path() -> Path:
    """Get the path to the main config file."""
    return Path.home() / ".obsidian_vault_sync.conf"


def create_default_config() -> Path:
    """Create default config file and return its path."""
    config_path = get_config_path()

    if config_path.exists():
        return config_path

    # Create config with defaults
    config_path.write_text(json.dumps(DEFAULT_CONFIG, indent=2), encoding='utf-8')

    print("=" * 70, file=sys.stderr)
    print("CONFIGURATION FILE CREATED", file=sys.stderr)
    print("=" * 70, file=sys.stderr)
    print(f"\nA default configuration file has been created at:", file=sys.stderr)
    print(f"  {config_path}", file=sys.stderr)
    print(f"\n⚠️  IMPORTANT: Please edit this file to set your vault path!", file=sys.stderr)
    print(f"\nCurrent vault path is set to:", file=sys.stderr)
    print(f"  {DEFAULT_CONFIG['vault_path']}", file=sys.stderr)
    print(f"\nIf this is incorrect, update the 'vault_path' field in the config file.", file=sys.stderr)
    print("=" * 70, file=sys.stderr)
    print("", file=sys.stderr)

    return config_path


def load_config() -> dict:
    """Load configuration from ~/.obsidian_vault_sync.conf."""
    config_path = create_default_config()

    try:
        config = json.loads(config_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise ConfigError(
            f"Invalid JSON in config file {config_path}: {e}\n"
            f"Please fix the syntax or delete the file to regenerate it."
        )
    except Exception as e:
        raise ConfigError(f"Failed to read config file {config_path}: {e}")

    # Validate required fields
    if "vault_path" not in config:
        raise ConfigError(
            f"Missing 'vault_path' in config file {config_path}\n"
            f"Please add: \"vault_path\": \"/path/to/your/vault\""
        )

    return config


def get_claude_projects_path(vault_path: Path) -> Path:
    """Get the path to CLAUDE_PROJECTS.md."""
    return vault_path / "claude-chats" / "CLAUDE_PROJECTS.md"


def create_claude_projects_file(vault_path: Path) -> Path:
    """Create CLAUDE_PROJECTS.md with template and return its path."""
    projects_file = get_claude_projects_path(vault_path)

    if projects_file.exists():
        return projects_file

    # Ensure directory exists
    projects_file.parent.mkdir(parents=True, exist_ok=True)

    # Write template
    projects_file.write_text(CLAUDE_PROJECTS_TEMPLATE, encoding='utf-8')

    print(f"\nCreated CLAUDE_PROJECTS.md at:", file=sys.stderr)
    print(f"  {projects_file}", file=sys.stderr)
    print(f"\nYou can edit this file to add or remove Claude project directories.", file=sys.stderr)
    print(f"Use checkboxes to enable/disable projects:\n", file=sys.stderr)
    print(f"  - [x] ~/.claude/projects/  (enabled)", file=sys.stderr)
    print(f"  - [ ] ~/other/path/        (disabled)\n", file=sys.stderr)

    return projects_file


def parse_claude_projects(vault_path: Path) -> list:
    """
    Parse CLAUDE_PROJECTS.md and return list of enabled project paths.

    Looks for markdown checkbox items:
    - [x] /path/to/project  (enabled)
    - [ ] /path/to/project  (disabled)

    Ignores frontmatter and code blocks.
    """
    projects_file = create_claude_projects_file(vault_path)

    try:
        content = projects_file.read_text(encoding='utf-8')
    except Exception as e:
        raise ConfigError(f"Failed to read {projects_file}: {e}")

    enabled_projects = []
    in_frontmatter = False
    in_code_block = False

    # Match markdown checkbox items: - [x] path
    # Pattern: optional whitespace, dash, [x] or [X], then the path
    pattern = r'^\s*-\s*\[([xX])\]\s+(.+?)(?:\s+#.*)?$'

    for line in content.split('\n'):
        # Handle frontmatter (--- ... ---)
        if line.strip() == '---':
            if not in_frontmatter and not in_code_block:
                in_frontmatter = True
                continue
            elif in_frontmatter:
                in_frontmatter = False
                continue

        # Handle code blocks (``` ... ```)
        if line.strip().startswith('```'):
            in_code_block = not in_code_block
            continue

        # Skip lines in frontmatter or code blocks
        if in_frontmatter or in_code_block:
            continue

        match = re.match(pattern, line)
        if match:
            checked = match.group(1).lower() == 'x'
            path_str = match.group(2).strip()

            if checked and path_str:
                # Expand ~ and environment variables
                expanded_path = Path(path_str).expanduser()
                enabled_projects.append(str(expanded_path))

    if not enabled_projects:
        print("\n⚠️  Warning: No enabled projects found in {projects_file}", file=sys.stderr)
        print("Please edit the file and check (use [x]) the projects you want to sync.\n", file=sys.stderr)

    return enabled_projects


def validate_config(config: dict) -> None:
    """Validate configuration and raise ConfigError if invalid."""
    vault_path = Path(config['vault_path']).expanduser()

    # Check if vault path exists
    if not vault_path.exists():
        raise ConfigError(
            f"Vault path does not exist: {vault_path}\n"
            f"Please create the directory or update 'vault_path' in {get_config_path()}"
        )

    if not vault_path.is_dir():
        raise ConfigError(
            f"Vault path is not a directory: {vault_path}\n"
            f"Please update 'vault_path' in {get_config_path()}"
        )

    # Check if vault is writable
    if not os.access(vault_path, os.W_OK):
        raise ConfigError(
            f"Vault path is not writable: {vault_path}\n"
            f"Please check permissions."
        )


def load_full_config() -> dict:
    """
    Load complete configuration from both sources.

    Returns a merged config dict with:
    - Settings from ~/.obsidian_vault_sync.conf
    - Claude project paths from CLAUDE_PROJECTS.md
    """
    # Load main config
    config = load_config()

    # Expand vault path
    vault_path = Path(config['vault_path']).expanduser()

    # Validate
    validate_config(config)

    # Parse Claude projects
    claude_project_paths = parse_claude_projects(vault_path)

    # Add to config
    config['claude_project_paths'] = claude_project_paths
    config['vault_path_resolved'] = vault_path

    return config


if __name__ == "__main__":
    """Test configuration loading."""
    print("Testing configuration system...\n")

    try:
        config = load_full_config()
        print("✓ Configuration loaded successfully!\n")
        print(f"Vault path: {config['vault_path_resolved']}")
        print(f"Conversation folder: {config['conversation_folder']}")
        print(f"Claude project paths ({len(config['claude_project_paths'])}):")
        for path in config['claude_project_paths']:
            print(f"  - {path}")
        print(f"\nProjects ({len(config['projects'])}):")
        for proj in config['projects']:
            print(f"  - {proj['label']} ({proj['tag']})")
    except ConfigError as e:
        print(f"✗ Configuration error:\n{e}", file=sys.stderr)
        sys.exit(1)

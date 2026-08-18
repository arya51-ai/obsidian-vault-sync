"""
Configuration management for Obsidian Vault Sync

Handles two-tier configuration:
1. ~/.obsidian_vault_sync.conf - Global settings (vault path, etc.)
2. {vault}/claude-chats/CLAUDE_PROJECTS.md - Project paths with checkbox syntax
"""

from __future__ import annotations

import json
import os
import platform
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def _get_default_vault_path() -> str:
    """Get the default vault path based on the operating system."""
    system = platform.system()
    home = Path.home()

    if system == "Windows":
        # Windows: Use OneDrive Documents if available, otherwise regular Documents
        onedrive_docs = home / "OneDrive" / "Documents" / "obsidian" / "my-notes"
        regular_docs = home / "Documents" / "obsidian" / "my-notes"
        # Prefer OneDrive if it exists, otherwise use regular Documents
        default_path = onedrive_docs if (home / "OneDrive").exists() else regular_docs
    elif system == "Darwin":  # macOS
        default_path = home / "Documents" / "obsidian" / "my-notes"
    else:  # Linux and others
        default_path = home / "Documents" / "obsidian" / "my-notes"

    return str(default_path)


# Default configuration template
DEFAULT_CONFIG = {
    "vault_path": _get_default_vault_path(),
    "conversation_folder": "claude-chats",
    "format_version": 4,
    "selective_mode": False,
    "vault_tag": "#vault",
    "copilot_dir": None,
}

# Default CLAUDE_PROJECTS.md template
CLAUDE_PROJECTS_TEMPLATE = """# Claude Projects

This file controls which Claude project directories are synced to Obsidian.

Use checkboxes to enable/disable projects. Add or remove project paths as needed.
Paths starting with ~ will be expanded.

You can optionally add project metadata inline using pipe-separated attributes:
- label: Display name for the project
- hub: Project hub folder name in Obsidian
- tag: Tag to apply to notes from this project
- kw: Comma-separated keywords for matching

**Example:**
```
- [x] ~/.claude/projects/ | label: My Project | hub: my_project | tag: myproj | kw: python,api
- [ ] ~/other/project/.claude/config/ | label: Other Project | tag: other
```

## Active Projects

- [x] ~/.claude/projects/

## Additional Projects

Add additional project paths below (one per line with checkbox):

"""


class ConfigError(Exception):
    """Configuration error"""


@dataclass
class AppConfig:
    """Application configuration holder."""

    # Core paths
    vault_path_resolved: Path
    conv_dir: Path
    manifest_path: Path

    # Claude project settings
    claude_project_paths: list[str] = field(default_factory=list)
    project_metadata: list[dict[str, Any]] = field(default_factory=list)
    projects: list[dict[str, Any]] = field(default_factory=list)

    # Configuration settings
    vault_path: str = ""
    conversation_folder: str = "claude-chats"
    format_version: int = 4
    selective_mode: bool = False
    vault_tag: str = "#vault"
    copilot_dir: str | None = None

    # Miscellaneous project
    misc_project: dict[str, Any] = field(
        default_factory=lambda: {"label": "Misc", "hub": None, "tag": "misc", "kw": []}
    )

    @property
    def manifest(self) -> Path:
        """Alias for manifest_path for backward compatibility."""
        return self.manifest_path


def _get_config_path() -> Path:
    """Get the path to the main config file."""
    return Path.home() / ".obsidian_vault_sync.conf"


def _is_valid_obsidian_vault(path: Path) -> bool:
    """Check if a directory is a valid Obsidian vault (contains .obsidian folder)."""
    if not path.exists() or not path.is_dir():
        return False
    return (path / ".obsidian").exists() and (path / ".obsidian").is_dir()


def _interactive_init() -> dict:
    """
    Interactive Q&A-style configuration setup (similar to cookiecutter).

    Returns a dict with user-provided configuration values.
    """
    config = DEFAULT_CONFIG.copy()
    config_path = _get_config_path()

    # Load existing config if it exists
    if config_path.exists():
        try:
            existing = json.loads(config_path.read_text(encoding="utf-8"))
            config.update(existing)
        except Exception:
            pass  # Use defaults if can't read existing

    # 1. Vault path
    while True:
        default_vault = config["vault_path"]
        vault_input = input(f"vault_path [{default_vault}]: ").strip()

        # Accept default if user just presses Enter
        if not vault_input:
            vault_input = default_vault

        # Expand ~ and environment variables
        vault_path = Path(vault_input).expanduser()

        # Validate vault
        if not vault_path.exists():
            print(f"Error: Directory does not exist: {vault_path}")
            sys.exit(1)

        if not vault_path.is_dir():
            print(f"Error: Not a directory: {vault_path}")
            sys.exit(1)

        if not _is_valid_obsidian_vault(vault_path):
            print(f"Error: Not a valid Obsidian vault (missing .obsidian folder): {vault_path}")
            sys.exit(1)

        config["vault_path"] = str(vault_path)
        break

    # 2. Conversation folder name
    default_folder = config["conversation_folder"]
    folder_input = input(f"conversation_folder [{default_folder}]: ").strip()
    if folder_input:
        config["conversation_folder"] = folder_input

    return config


def _create_default_config(interactive: bool = False) -> Path:
    """Create default config file and return its path."""
    config_path = _get_config_path()

    if config_path.exists() and not interactive:
        return config_path

    if interactive:
        # Interactive mode: use Q&A to gather config
        config = _interactive_init()
    else:
        # Non-interactive mode: use defaults (should not happen with new flow)
        config = DEFAULT_CONFIG.copy()

    # Create config with gathered or default values
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    return config_path


def _load_config() -> dict:
    """Load configuration from ~/.obsidian_vault_sync.conf."""
    config_path = _create_default_config()

    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConfigError(
            f"Invalid JSON in config file {config_path}: {e}\n"
            f"Please fix the syntax or delete the file to regenerate it."
        ) from e
    except Exception as e:
        raise ConfigError(f"Failed to read config file {config_path}: {e}") from e

    # Validate required fields
    if "vault_path" not in config:
        raise ConfigError(
            f"Missing 'vault_path' in config file {config_path}\n"
            f'Please add: "vault_path": "/path/to/your/vault"'
        )

    return config


def _get_claude_projects_path(vault_path: Path) -> Path:
    """Get the path to CLAUDE_PROJECTS.md."""
    return vault_path / "claude-chats" / "CLAUDE_PROJECTS.md"


def _create_claude_projects_file(vault_path: Path) -> Path:
    """Create CLAUDE_PROJECTS.md with template and return its path."""
    projects_file = _get_claude_projects_path(vault_path)

    if projects_file.exists():
        return projects_file

    # Ensure directory exists
    projects_file.parent.mkdir(parents=True, exist_ok=True)

    # Write template
    projects_file.write_text(CLAUDE_PROJECTS_TEMPLATE, encoding="utf-8")

    return projects_file


def _parse_claude_projects(vault_path: Path) -> tuple:
    """
    Parse CLAUDE_PROJECTS.md and return enabled project paths and metadata.

    Looks for markdown checkbox items with optional inline metadata:
    - [x] /path/to/project  (enabled, no metadata)
    - [x] /path/to/project | label: My Project | tag: myproj  (enabled with metadata)
    - [ ] /path/to/project  (disabled)

    Ignores frontmatter and code blocks.

    Returns:
        tuple: (project_paths, project_metadata)
            - project_paths: list of enabled project path strings
            - project_metadata: list of dicts with path and metadata
    """
    projects_file = _create_claude_projects_file(vault_path)

    try:
        content = projects_file.read_text(encoding="utf-8")
    except Exception as e:
        raise ConfigError(f"Failed to read {projects_file}: {e}") from e

    enabled_projects = []
    project_metadata = []
    in_frontmatter = False
    in_code_block = False

    # Match markdown checkbox items: - [x] path | optional metadata
    # Pattern: optional whitespace, dash, [x] or [X], path, optional pipe and metadata
    pattern = r"^\s*-\s*\[([xX])\]\s+([^\|#]+?)(?:\s*\|\s*(.+?))?(?:\s+#.*)?$"

    for line in content.split("\n"):
        # Handle frontmatter (--- ... ---)
        if line.strip() == "---":
            if not in_frontmatter and not in_code_block:
                in_frontmatter = True
                continue
            elif in_frontmatter:
                in_frontmatter = False
                continue

        # Handle code blocks (``` ... ```)
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue

        # Skip lines in frontmatter or code blocks
        if in_frontmatter or in_code_block:
            continue

        match = re.match(pattern, line)
        if match:
            checked = match.group(1).lower() == "x"
            path_str = match.group(2).strip()
            metadata_str = match.group(3)

            if checked and path_str:
                # Expand ~ and environment variables
                expanded_path = Path(path_str).expanduser()
                path_abs = str(expanded_path)
                enabled_projects.append(path_abs)

                # Parse inline metadata if present
                metadata: dict[str, Any] = {"path": path_abs}
                if metadata_str:
                    # Parse pipe-separated key: value pairs
                    parts = [p.strip() for p in metadata_str.split("|")]
                    for part in parts:
                        if ":" in part:
                            key, value = part.split(":", 1)
                            key = key.strip()
                            value = value.strip()

                            # Handle keywords as a list
                            if key == "kw":
                                metadata[key] = [k.strip() for k in value.split(",")]
                            else:
                                metadata[key] = value

                project_metadata.append(metadata)

    return enabled_projects, project_metadata


def _validate_config(config: dict) -> None:
    """Validate configuration and raise ConfigError if invalid."""
    vault_path = Path(config["vault_path"]).expanduser()

    # Check if vault path exists
    if not vault_path.exists():
        raise ConfigError(
            f"Vault path does not exist: {vault_path}\n"
            f"Please create the directory or update 'vault_path' in {_get_config_path()}"
        )

    if not vault_path.is_dir():
        raise ConfigError(
            f"Vault path is not a directory: {vault_path}\n"
            f"Please update 'vault_path' in {_get_config_path()}"
        )

    # Check if vault is writable
    if not os.access(vault_path, os.W_OK):
        raise ConfigError(f"Vault path is not writable: {vault_path}\nPlease check permissions.")


# Global APP_CONFIG instance (initialized on first access)
_APP_CONFIG: AppConfig | None = None


def _get_app_config() -> AppConfig:
    """
    Get the global APP_CONFIG instance.

    Lazily loads configuration on first access.
    Subsequent calls return the cached instance.
    """
    global _APP_CONFIG
    if _APP_CONFIG is None:
        _APP_CONFIG = load_full_config()
    return _APP_CONFIG


def load_full_config() -> AppConfig:
    """
    Load complete configuration from both sources.

    Returns an AppConfig instance with:
    - Settings from ~/.obsidian_vault_sync.conf
    - Claude project paths and metadata from CLAUDE_PROJECTS.md
    """
    # Load main config
    config = _load_config()

    # Expand vault path
    vault_path = Path(config["vault_path"]).expanduser()

    # Validate
    _validate_config(config)

    # Parse Claude projects (returns paths and metadata)
    claude_project_paths, project_metadata = _parse_claude_projects(vault_path)

    # Merge metadata from CLAUDE_PROJECTS.md with legacy config
    # Priority: inline metadata > config file projects array
    merged_projects = []

    # Start with metadata from CLAUDE_PROJECTS.md
    for meta in project_metadata:
        merged_projects.append(meta)

    # Add legacy projects from config file if not already present
    # Match by path if possible, otherwise just include them
    if "projects" in config:
        for legacy_proj in config["projects"]:
            # Legacy projects don't have a path, so just add them with default fields
            # These can be used as fallbacks or defaults
            merged_projects.append(
                {
                    "label": legacy_proj.get("label"),
                    "hub": legacy_proj.get("hub"),
                    "tag": legacy_proj.get("tag"),
                    "kw": legacy_proj.get("kw", []),
                    "path": None,  # Legacy project without path
                }
            )

    # Build conversation directory and manifest path
    conv_dir = vault_path / config.get("conversation_folder", "claude-chats")
    manifest_path = vault_path / ".sync" / "manifest.json"

    # Create and return AppConfig instance
    return AppConfig(
        vault_path_resolved=vault_path,
        conv_dir=conv_dir,
        manifest_path=manifest_path,
        claude_project_paths=claude_project_paths,
        project_metadata=project_metadata,
        projects=merged_projects,
        vault_path=config["vault_path"],
        conversation_folder=config.get("conversation_folder", "claude-chats"),
        format_version=config.get("format_version", 4),
        selective_mode=config.get("selective_mode", False),
        vault_tag=config.get("vault_tag", "#vault"),
        copilot_dir=config.get("copilot_dir"),
    )


def init_config(force: bool = False) -> None:
    """
    Initialize configuration interactively.

    Args:
        force: If True, run interactive setup even if config already exists
    """
    config_path = _get_config_path()

    if config_path.exists() and not force:
        print(f"Error: Configuration already exists at: {config_path}")
        sys.exit(1)

    # Run interactive setup
    _create_default_config(interactive=True)

    # Create CLAUDE_PROJECTS.md file
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        vault_path = Path(config["vault_path"]).expanduser()
        _create_claude_projects_file(vault_path)
    except Exception as e:
        print(f"Error: Could not create CLAUDE_PROJECTS.md: {e}", file=sys.stderr)
        sys.exit(1)


def load_configuration() -> AppConfig:
    """Load configuration from config files and set global APP_CONFIG."""
    config_path = _get_config_path()

    # Check if this is first run (no config exists)
    if not config_path.exists():
        init_config(force=False)
        # After init, reload the config
        global _APP_CONFIG
        _APP_CONFIG = None  # Reset cache

    try:
        config = _get_app_config()

        # Validate that we have project paths
        if not config.claude_project_paths:
            print(
                f"Warning: No Claude project paths configured in "
                f"{config.vault_path_resolved / 'claude-chats' / 'CLAUDE_PROJECTS.md'}",
                file=sys.stderr,
            )

        return config

    except ConfigError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)


APP_CONFIG: AppConfig = load_configuration()


# python  src/obsidian_vault_sync/config.py

if __name__ == "__main__":
    """Test configuration loading."""
    print("Testing configuration system...\n")

    try:
        config = load_full_config()
        print("✓ Configuration loaded successfully!\n")
        print(f"Vault path: {config.vault_path_resolved}")
        print(f"Conversation folder: {config.conversation_folder}")
        print(f"\nClaude project paths ({len(config.claude_project_paths)}):")
        for path in config.claude_project_paths:
            print(f"  - {path}")
        print(f"\nProject metadata from CLAUDE_PROJECTS.md ({len(config.project_metadata)}):")
        for proj in config.project_metadata:
            meta_parts = [f"path={proj['path']}"]
            if "label" in proj:
                meta_parts.append(f"label={proj['label']}")
            if "hub" in proj:
                meta_parts.append(f"hub={proj['hub']}")
            if "tag" in proj:
                meta_parts.append(f"tag={proj['tag']}")
            if "kw" in proj:
                meta_parts.append(f"kw={','.join(proj['kw'])}")
            print(f"  - {' | '.join(meta_parts)}")
        print(f"\nAll projects (merged) ({len(config.projects)}):")
        for proj in config.projects:
            if proj.get("path"):
                print(
                    f"  - {proj.get('label', 'Unlabeled')} ({proj.get('tag', 'no-tag')}) @ {proj['path']}"
                )
            else:
                print(
                    f"  - {proj.get('label', 'Unlabeled')} ({proj.get('tag', 'no-tag')}) [legacy]"
                )
    except ConfigError as e:
        print(f"✗ Configuration error:\n{e}", file=sys.stderr)
        sys.exit(1)

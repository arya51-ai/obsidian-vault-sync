"""Obsidian Vault Sync - Convert Claude (and Copilot) sessions to Obsidian notes."""

__version__ = "3.0.0"

from obsidian_vault_sync.config import (
    load_full_config,
    ConfigError,
)

__all__ = [
    "__version__",
    "load_full_config",
    "ConfigError",
]

"""Obsidian Vault Sync - Convert Claude (and Copilot) sessions to Obsidian notes."""

__version__ = "3.0.0"

from obsidian_vault_sync.config import (
    AppConfig,
    ConfigError,
    get_app_config,
    load_full_config,
)

__all__ = [
    "__version__",
    "AppConfig",
    "ConfigError",
    "get_app_config",
    "load_full_config",
]

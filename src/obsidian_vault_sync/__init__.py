"""Obsidian Vault Sync - Convert Claude (and Copilot) sessions to Obsidian notes."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("obsidian-vault-sync")
except PackageNotFoundError:
    # Package not installed, fallback for development
    __version__ = "0.0.0+dev"

from obsidian_vault_sync.config import APP_CONFIG, AppConfig

__all__ = [
    "APP_CONFIG",
    "AppConfig",
    "__version__",
]

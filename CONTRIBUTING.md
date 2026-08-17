# Contributing to obsidian-vault-sync

Thanks for considering contributing! This project welcomes bug reports, feature requests, and pull requests.

## Quick Start

### 1. Fork and clone

```bash
git clone https://github.com/YOUR-USERNAME/obsidian-vault-sync.git
cd obsidian-vault-sync
```

### 2. Set up development environment

```bash
# Install in editable mode with dev dependencies
uv sync --dev
source .venv/bin/activate
```

### 3. Run tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=obsidian_vault_sync --cov-report=term-missing

# Run specific test file
pytest tests/test_sync_core.py
```

### 4. Code quality

```bash
# Format code
ruff format .

# Check for issues
ruff check .

# Fix auto-fixable issues
ruff check --fix .
```

## Project Structure

```
obsidian-vault-sync/
├── src/obsidian_vault_sync/
│   ├── __init__.py       # Package metadata
│   ├── __main__.py       # Module entry point
│   ├── config.py         # Configuration management
│   ├── sync.py           # Main sync logic and CLI
│   └── mcp_server.py     # MCP server for Claude integration
├── tests/                # Test suite
│   ├── test_config.py
│   ├── test_sync_core.py
│   └── test_sync_helpers.py
├── pyproject.toml        # Package configuration
└── README.md
```

## Making Changes

### Code Style

- Follow PEP 8 (enforced by ruff)
- Use descriptive variable names
- Add docstrings to public functions
- Keep functions focused and small
- Line length: 100 characters max

### Testing

- Add tests for new features
- Ensure existing tests pass
- Aim for high coverage on core logic
- Use pytest fixtures in `tests/conftest.py`

### Commits

- Use clear, descriptive commit messages
- Reference issue numbers when applicable
- Keep commits atomic and focused

Example:
```
Fix selective sync tag detection in multi-line messages

- Strip noise tags before checking for vault tag
- Add test case for system-reminder edge case

Fixes #42
```

## Pull Request Process

1. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes**
   - Write code
   - Add/update tests
   - Update documentation if needed

3. **Run quality checks**
   ```bash
   ruff format .
   ruff check .
   pytest
   ```

4. **Commit and push**
   ```bash
   git add .
   git commit -m "Your descriptive message"
   git push origin feature/your-feature-name
   ```

5. **Open a pull request**
   - Describe what changed and why
   - Reference any related issues
   - Ensure CI checks pass

## Bug Reports

When filing a bug report, please include:

- Python version (`python --version`)
- Package version (`claude-obsidian-sync --version`)
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Relevant error messages or logs

## Feature Requests

Feature requests are welcome! Please:

- Check existing issues first to avoid duplicates
- Describe the use case clearly
- Explain why it would be useful
- Consider implementation complexity

## Development Tips

### Running sync locally during development

```bash
# Run the CLI directly
python -m obsidian_vault_sync

# Or use the installed command
claude-obsidian-sync
```

### Testing MCP server

```bash
# Test the MCP server locally
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | python -m obsidian_vault_sync.mcp_server
```

### Common development tasks

```bash
# Clean build artifacts
rm -rf dist/ build/ *.egg-info

# Rebuild package
uv pip install -e .

# Run specific test with verbose output
pytest tests/test_sync_core.py::test_classify -v
```

### Versioning

This project uses **single-source versioning**. The version number is defined in one place:

- **Source of truth:** `pyproject.toml` (the `version` field)

The version is automatically propagated to:
- `obsidian_vault_sync.__version__` (read via `importlib.metadata`)
- `claude-obsidian-sync --version` CLI output

**To update the version:**

1. Edit `pyproject.toml` and change the `version` field
2. Run `uv sync` to rebuild the package
3. Verify with: `claude-obsidian-sync --version`

**For releases:**

When creating a release, tag it to match the version:
```bash
# After updating version in pyproject.toml
git tag v0.2.0
git push origin v0.2.0
```

**Version numbering:**
- Follow [Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`
- MAJOR: Breaking changes
- MINOR: New features (backward compatible)
- PATCH: Bug fixes (backward compatible)

### Building for distribution

```bash
# Build wheel and source distribution
rm -rf dist && uv build --no-create-gitignore

# This creates:
# - dist/obsidian_vault_sync-*.whl (wheel package)
# - dist/obsidian_vault_sync-*.tar.gz (source distribution)

# Install the built wheel locally to test
uv pip install dist/obsidian_vault_sync-*.whl


```

Note: The `--no-create-gitignore` flag prevents `uv build` from creating a `.gitignore` file in the `dist/` folder, which is important for PyPI publishing workflows.

## Questions?

Open an issue or start a discussion. We're happy to help!

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

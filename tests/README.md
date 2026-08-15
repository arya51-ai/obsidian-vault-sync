# Tests for Obsidian Vault Sync

This directory contains the test suite for the obsidian-vault-sync project.

## Test Structure

```
tests/
├── __init__.py                 # Package marker
├── conftest.py                # Pytest fixtures and configuration
├── test_config.py             # Tests for config.py
├── test_sync_helpers.py       # Tests for sync.py helper functions
├── test_sync_core.py          # Tests for sync.py core conversion logic
├── fixtures/                  # Test data and fixtures
└── README.md                  # This file
```

## Running Tests

### Run all tests
```bash
pytest
```

### Run with verbose output
```bash
pytest -v
```

### Run specific test file
```bash
pytest tests/test_config.py
```

### Run specific test class
```bash
pytest tests/test_config.py::TestLoadConfig
```

### Run specific test
```bash
pytest tests/test_config.py::TestLoadConfig::test_load_config_success
```

### Run with coverage
```bash
pytest --cov=. --cov-report=term-missing
```

### Run only unit tests
```bash
pytest -m unit
```

### Run only integration tests
```bash
pytest -m integration
```

## Test Categories

Tests are organized into several categories:

### test_config.py
- Configuration file loading and validation
- Claude projects file parsing
- Default configuration creation
- Path validation

### test_sync_helpers.py
- String sanitization and formatting
- Timestamp parsing
- Content rendering (user/assistant)
- Tool summary generation
- Noise stripping from transcripts

### test_sync_core.py
- Conversation classification
- Transcript conversion (Claude and Copilot)
- Note writing and formatting
- Manifest management
- Index generation
- Selective sync mode

## Fixtures

Common fixtures are defined in `conftest.py`:

- `temp_vault` - Temporary vault directory structure
- `sample_config` - Sample configuration dict
- `sample_projects` - Sample project configurations
- `sample_claude_transcript` - Mock Claude transcript data
- `sample_copilot_chat` - Mock Copilot chat data
- `sample_manifest` - Sample manifest data
- `mock_transcript_file` - Creates a mock .jsonl transcript file
- `mock_copilot_file` - Creates a mock Copilot JSON file

## Writing New Tests

When adding new tests:

1. Use descriptive test names that explain what is being tested
2. Use appropriate fixtures from `conftest.py`
3. Group related tests in classes (e.g., `TestClassName`)
4. Add markers for categorization (`@pytest.mark.unit`, etc.)
5. Keep tests isolated - they should not depend on each other
6. Use `tmp_path` fixture for file operations

Example:
```python
class TestNewFeature:
    """Test new feature functionality"""

    def test_feature_basic_case(self, temp_vault):
        """Test basic functionality"""
        # Arrange
        input_data = "test"

        # Act
        result = new_feature(input_data)

        # Assert
        assert result == "expected"
```

## Dependencies

The test suite requires:
- pytest >= 6.0
- Python >= 3.7

Optional but recommended:
- pytest-cov (for coverage reports)
- pytest-xdist (for parallel test execution)

Install test dependencies:
```bash
uv pip install pytest pytest-cov pytest-xdist
```

## Continuous Integration

Tests should pass before merging code. Consider setting up GitHub Actions or similar CI to run tests automatically.

## Troubleshooting

### Import errors
Make sure you're running pytest from the project root directory.

### Fixture not found
Check that `conftest.py` is in the tests directory.

### Test discovery issues
Ensure test files follow the naming convention `test_*.py`.

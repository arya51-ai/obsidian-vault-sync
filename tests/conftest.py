#!/usr/bin/env python3
"""
Pytest configuration and fixtures for obsidian-vault-sync tests
"""

import json
import pytest
from pathlib import Path
from datetime import datetime, timezone


@pytest.fixture
def temp_vault(tmp_path):
    """Create a temporary vault structure"""
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "claude-chats").mkdir()
    (vault / "Memory").mkdir()
    return vault


@pytest.fixture
def sample_config(temp_vault):
    """Create a sample configuration dict"""
    return {
        "vault_path": str(temp_vault),
        "conversation_folder": "claude-chats",
        "format_version": 4,
        "selective_mode": False,
        "vault_tag": "#vault",
        "copilot_dir": None
    }


@pytest.fixture
def sample_projects():
    """Sample project configurations"""
    return [
        {
            "label": "Python Dev",
            "hub": "python-hub",
            "tag": "python",
            "kw": ["python", "django", "flask", "pytest"]
        },
        {
            "label": "JavaScript",
            "hub": "js-hub",
            "tag": "javascript",
            "kw": ["javascript", "react", "node", "npm"]
        },
        {
            "label": "DevOps",
            "hub": "devops-hub",
            "tag": "devops",
            "kw": ["docker", "kubernetes", "aws", "terraform"]
        }
    ]


@pytest.fixture
def sample_claude_transcript():
    """Sample Claude transcript lines"""
    return [
        json.dumps({
            "type": "ai-title",
            "aiTitle": "Python Testing Tutorial"
        }),
        json.dumps({
            "type": "user",
            "timestamp": "2024-01-15T10:00:00Z",
            "cwd": "/home/user/project",
            "message": {
                "content": "How do I write tests in Python?"
            }
        }),
        json.dumps({
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "text",
                        "text": "I'll help you write tests in Python using pytest."
                    }
                ]
            }
        }),
        json.dumps({
            "type": "user",
            "message": {
                "content": "Can you show me an example?"
            }
        }),
        json.dumps({
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "text",
                        "text": "Here's a basic example:"
                    },
                    {
                        "type": "tool_use",
                        "name": "Write",
                        "input": {
                            "file_path": "/test_example.py",
                            "content": "def test_addition():\n    assert 1 + 1 == 2"
                        }
                    }
                ]
            }
        })
    ]


@pytest.fixture
def sample_copilot_chat():
    """Sample Copilot chat export"""
    return {
        "sessionId": "copilot-session-123",
        "title": "JavaScript Help",
        "requests": [
            {
                "message": {
                    "text": "How do I use async/await in JavaScript?"
                },
                "timestamp": 1705318200000,
                "response": {
                    "value": "Async/await is syntactic sugar for Promises..."
                }
            },
            {
                "message": {
                    "text": "Can you show an example?"
                },
                "timestamp": 1705318260000,
                "response": {
                    "value": "Here's an example:\n\nasync function fetchData() {\n  const response = await fetch(url);\n  return response.json();\n}"
                }
            }
        ]
    }


@pytest.fixture
def sample_manifest():
    """Sample manifest data"""
    return {
        "_format": 4,
        "session-001": {
            "mtime": 1705318200.0,
            "out": "/vault/claude-chats/2024-01/2024-01-15 - Test Session.md",
            "date": "2024-01-15",
            "project": "Python Dev",
            "hub": "python-hub"
        },
        "session-002": {
            "mtime": 1705404600.0,
            "out": "/vault/claude-chats/2024-01/2024-01-16 - Another Session.md",
            "date": "2024-01-16",
            "project": "JavaScript",
            "hub": "js-hub"
        }
    }


@pytest.fixture
def claude_projects_content():
    """Sample CLAUDE_PROJECTS.md content"""
    return """# Claude Projects

This file controls which Claude project directories are synced.

## Active Projects

- [x] ~/.claude/projects/ | label: Main Project | hub: main_hub | tag: main | kw: python,testing
- [x] ~/work/.claude/projects/ | label: Work Project | tag: work

## Disabled Projects

- [ ] ~/old/.claude/projects/

## Notes

Additional documentation here.
"""


@pytest.fixture
def mock_transcript_file(tmp_path, sample_claude_transcript):
    """Create a mock transcript file"""
    transcript = tmp_path / "session-123.jsonl"
    transcript.write_text("\n".join(sample_claude_transcript))
    return transcript


@pytest.fixture
def mock_copilot_file(tmp_path, sample_copilot_chat):
    """Create a mock Copilot chat file"""
    copilot = tmp_path / "copilot-session.json"
    copilot.write_text(json.dumps(sample_copilot_chat))
    return copilot


@pytest.fixture(autouse=True)
def reset_sync_globals():
    """Reset sync.py global variables before each test"""
    from obsidian_vault_sync import sync

    # Store original values
    original_values = {
        'CONFIG': sync.CONFIG,
        'CLAUDE_PROJECT_PATHS': sync.CLAUDE_PROJECT_PATHS,
        'VAULT': sync.VAULT,
        'CONV_DIR': sync.CONV_DIR,
        'MANIFEST': sync.MANIFEST,
        'FORMAT': sync.FORMAT,
        'SELECTIVE_MODE': sync.SELECTIVE_MODE,
        'VAULT_TAG': sync.VAULT_TAG,
        'COPILOT_DIR': sync.COPILOT_DIR,
        'PROJECTS': sync.PROJECTS,
    }

    yield

    # Restore original values
    sync.CONFIG = original_values['CONFIG']
    sync.CLAUDE_PROJECT_PATHS = original_values['CLAUDE_PROJECT_PATHS']
    sync.VAULT = original_values['VAULT']
    sync.CONV_DIR = original_values['CONV_DIR']
    sync.MANIFEST = original_values['MANIFEST']
    sync.FORMAT = original_values['FORMAT']
    sync.SELECTIVE_MODE = original_values['SELECTIVE_MODE']
    sync.VAULT_TAG = original_values['VAULT_TAG']
    sync.COPILOT_DIR = original_values['COPILOT_DIR']
    sync.PROJECTS = original_values['PROJECTS']

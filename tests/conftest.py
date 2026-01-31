"""
Pytest Configuration and Fixtures

This module provides shared fixtures for all tests including:
- Temporary vault creation
- Mock Notion clients
- Test configuration files
- Sample test data
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock
from typing import Generator


@pytest.fixture
def temp_vault() -> Generator[str, None, None]:
    """
    Create a temporary vault with test files

    Yields:
        Path to temporary vault directory
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        vault = Path(tmpdir)

        # Create basic test files
        (vault / "note1.md").write_text("# Note 1\n\nThis is a basic note.")
        (vault / "note2.md").write_text("# Note 2\n\nLink to [[note1]]")
        (vault / "note3.md").write_text("# Note 3\n\nAnother [[note1|link]] here.")

        # Create subfolder with notes
        (vault / "folder").mkdir()
        (vault / "folder" / "note4.md").write_text("# Note 4\n\nIn a folder.")

        # Create nested folder
        (vault / "folder" / "subfolder").mkdir()
        (vault / "folder" / "subfolder" / "note5.md").write_text("# Note 5\n\nNested note.")

        # Create Attachments folder with test images
        (vault / "Attachments").mkdir()
        (vault / "Attachments" / "test.png").write_bytes(b"PNG_FAKE_DATA")
        (vault / "Attachments" / "image.jpg").write_bytes(b"JPG_FAKE_DATA")

        # Create .obsidian folder (should be excluded)
        (vault / ".obsidian").mkdir()
        (vault / ".obsidian" / "config.json").write_text("{}")

        yield str(vault)


@pytest.fixture
def temp_config_file(temp_vault) -> Generator[str, None, None]:
    """
    Create a temporary configuration file

    Yields:
        Path to temporary config file
    """
    config_content = f"""notion:
  token: secret_test_token_12345
  parent_page_id: test-page-id-12345
  api_version: "2025-09-03"

vault:
  path: {temp_vault}
  include_patterns:
    - "**/*.md"
  exclude_patterns:
    - ".obsidian/**"
    - ".trash/**"

migration:
  dry_run: false
  resume_on_failure: true
  create_backup: true
  backup_path: ./backup

rate_limit:
  max_concurrent_requests: 3
  requests_per_second: 3
  retry_attempts: 3

content:
  preserve_frontmatter: true
  convert_tags: true
  convert_wikilinks: true
  wikilink_mode: url

images:
  max_size_mb: 18
  quality: 85

state:
  database_path: ./test_migration_state.db
  enable_checkpointing: true

logging:
  level: INFO
  file: ./test_migration.log
"""

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(config_content)
        temp_path = f.name

    yield temp_path

    # Cleanup
    if os.path.exists(temp_path):
        os.unlink(temp_path)


@pytest.fixture
def mock_notion_client() -> Mock:
    """
    Create a mock Notion client

    Returns:
        Mock Notion client with common methods
    """
    client = Mock()

    # Mock create_page method
    client.create_page.return_value = {
        "id": "mock-page-id-12345",
        "url": "https://notion.so/mock-page-id-12345",
        "created_time": "2026-01-31T00:00:00.000Z"
    }

    # Mock append_blocks method
    client.append_blocks.return_value = None

    # Mock upload_file method
    client.upload_file.return_value = "https://notion.so/files/mock-file-url"

    # Mock get_page method
    client.get_page.return_value = {
        "id": "mock-page-id-12345",
        "properties": {}
    }

    return client


@pytest.fixture
def temp_image() -> Generator[str, None, None]:
    """
    Create a temporary test image file

    Yields:
        Path to temporary image file
    """
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        # Write fake PNG data
        f.write(b'\x89PNG\r\n\x1a\n' + b'\x00' * 100)
        temp_path = f.name

    yield temp_path

    # Cleanup
    if os.path.exists(temp_path):
        os.unlink(temp_path)


@pytest.fixture
def sample_markdown_content() -> str:
    """
    Sample markdown content for testing

    Returns:
        Sample markdown string
    """
    return """---
title: Test Note
tags: [test, sample]
created: 2026-01-31
---

# Test Note

This is a test note with **bold** and *italic* text.

## Links

Link to [[Other Note]] and [[Another Note|with alias]].

## Images

![[test-image.png]]

![Alt text](path/to/image.jpg)

## Code

Inline `code` and block:

```python
def hello():
    print("Hello, World!")
```

## Lists

- Item 1
- Item 2
  - Nested item
- Item 3

## Tasks

- [ ] Todo 1
- [x] Done 1
- [ ] Todo 2

## Tags

#tag1 #nested/tag2
"""


@pytest.fixture
def sample_wikilinks_content() -> str:
    """
    Sample content with various wikilink formats

    Returns:
        Markdown string with wikilinks
    """
    return """# Wikilinks Test

Basic link: [[Note 1]]

Link with alias: [[Note 2|My Alias]]

Link to heading: [[Note 3#Section]]

Link to heading with alias: [[Note 4#Section|Custom Text]]

Multiple [[links]] in [[one]] line.
"""


@pytest.fixture
def sample_frontmatter_content() -> str:
    """
    Sample content with frontmatter

    Returns:
        Markdown string with YAML frontmatter
    """
    return """---
title: My Note
author: Test User
tags:
  - tag1
  - tag2
created: 2026-01-31
modified: 2026-02-01
status: draft
---

# Content

This is the body content.
"""


@pytest.fixture
def temp_state_db() -> Generator[str, None, None]:
    """
    Create a temporary state database file

    Yields:
        Path to temporary database file
    """
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        temp_path = f.name

    yield temp_path

    # Cleanup
    if os.path.exists(temp_path):
        os.unlink(temp_path)


# Test data constants
TEST_NOTES = {
    "basic": "# Basic Note\n\nSimple content.",
    "with_links": "# Note\n\nLink to [[other]].",
    "with_images": "# Note\n\n![[image.png]]",
    "with_code": "# Note\n\n```python\nprint('hello')\n```",
    "empty": "",
    "only_frontmatter": "---\ntitle: Test\n---\n"
}

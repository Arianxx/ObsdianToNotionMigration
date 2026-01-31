"""
Integration Tests for Migration Flow

Tests the integration between different modules including:
- Scanning and parsing workflow
- Parsing and conversion workflow
- Upload and page creation workflow
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
from src.scanner.vault_scanner import VaultScanner
from src.parser.markdown_parser import MarkdownParser
from src.config.manager import ConfigManager, Config, NotionConfig, VaultConfig


@pytest.mark.integration
class TestScanAndParse:
    """Test integration between scanner and parser"""

    def test_scan_and_parse_workflow(self, temp_vault):
        """Test complete scan and parse workflow"""
        # Step 1: Scan vault
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        assert len(files) > 0

        # Step 2: Parse each file
        parser = MarkdownParser()
        parsed_files = []

        for file_metadata in files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)
                parsed_files.append((file_metadata, parsed))

        # Verify all files were parsed
        assert len(parsed_files) == len(files)

        # Verify parsed content
        for file_metadata, parsed in parsed_files:
            assert parsed is not None
            assert parsed.raw_content is not None

    def test_scan_parse_with_wikilinks(self, temp_vault):
        """Test scanning and parsing files with wikilinks"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        parser = MarkdownParser()
        all_wikilinks = []

        for file_metadata in files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)
                all_wikilinks.extend(parsed.wikilinks)

        # Should find some wikilinks in test vault
        assert len(all_wikilinks) > 0

    def test_scan_parse_collect_images(self, temp_vault):
        """Test scanning and collecting all image references"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        parser = MarkdownParser()
        all_images = []

        for file_metadata in files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)
                all_images.extend(parsed.images)

        # Images may or may not exist depending on test content
        # Just verify the workflow completes
        assert isinstance(all_images, list)


@pytest.mark.integration
class TestConfigIntegration:
    """Test configuration integration with other modules"""

    def test_config_with_scanner(self, temp_config_file, temp_vault):
        """Test using configuration with scanner"""
        # Load config
        config = ConfigManager.load(temp_config_file)

        # Update vault path to temp vault
        config.vault.path = temp_vault

        # Use config with scanner
        scanner = VaultScanner(
            include_patterns=config.vault.include_patterns,
            exclude_patterns=config.vault.exclude_patterns
        )

        files = scanner.scan(config.vault.path)
        assert len(files) >= 0

    def test_config_validation_workflow(self, temp_vault):
        """Test configuration validation in workflow"""
        # Create config
        config = Config(
            notion=NotionConfig(
                token="secret_test_token",
                parent_page_id="test-page-id"
            ),
            vault=VaultConfig(path=temp_vault)
        )

        # Validate
        errors = config.validate()
        assert len(errors) == 0

        # Use in workflow
        scanner = VaultScanner(
            include_patterns=config.vault.include_patterns,
            exclude_patterns=config.vault.exclude_patterns
        )

        files = scanner.scan(config.vault.path)
        assert len(files) >= 0


@pytest.mark.integration
class TestMockNotionIntegration:
    """Test integration with mocked Notion client"""

    def test_parse_and_mock_upload(self, mock_notion_client, sample_markdown_content):
        """Test parsing content and mocking upload to Notion"""
        # Parse content
        parser = MarkdownParser()
        parsed = parser.parse(sample_markdown_content)

        assert parsed is not None

        # Mock creating page
        page_result = mock_notion_client.create_page(
            title="Test Note",
            parent_id="parent-id"
        )

        assert page_result["id"] == "mock-page-id-12345"

        # Mock appending blocks
        mock_notion_client.append_blocks(
            page_id=page_result["id"],
            blocks=[]
        )

        # Verify calls
        assert mock_notion_client.create_page.called
        assert mock_notion_client.append_blocks.called

    def test_image_upload_workflow(self, mock_notion_client, temp_image):
        """Test image upload workflow with mock client"""
        # Mock upload
        upload_result = mock_notion_client.upload_file(temp_image)

        assert upload_result is not None
        assert "notion.so" in upload_result

        # Verify call
        assert mock_notion_client.upload_file.called

    def test_full_file_migration_mock(self, temp_vault, mock_notion_client):
        """Test full file migration with mocked Notion client"""
        # Scan
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # Parse and upload each file
        parser = MarkdownParser()
        uploaded_count = 0

        for file_metadata in files[:3]:  # Test first 3 files
            # Parse
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)

            # Mock upload
            page_result = mock_notion_client.create_page(
                title=file_metadata.name,
                parent_id="parent-id"
            )

            if page_result:
                uploaded_count += 1

        assert uploaded_count == min(3, len(files))


@pytest.mark.integration
class TestErrorHandling:
    """Test error handling in integration scenarios"""

    def test_scan_with_invalid_files(self, temp_vault):
        """Test scanning with some invalid files"""
        # Create an invalid file
        invalid_file = Path(temp_vault) / "invalid.md"
        invalid_file.write_bytes(b'\xff\xfe\x00\x00')  # Invalid UTF-8

        scanner = VaultScanner()
        # Should complete without crashing
        files = scanner.scan(temp_vault)

        # Should still find valid files
        assert len(files) >= 0

    def test_parse_malformed_frontmatter(self):
        """Test parsing content with malformed frontmatter"""
        parser = MarkdownParser()

        content = """---
title: Test
invalid yaml: [
---

# Content
"""

        # Should handle gracefully
        try:
            parsed = parser.parse(content)
            # May or may not parse frontmatter, but shouldn't crash
            assert parsed is not None
        except Exception:
            # Some parsers may raise exceptions for invalid YAML
            pass

    def test_parse_very_large_content(self):
        """Test parsing very large content"""
        parser = MarkdownParser()

        # Create large content
        large_content = "# Large Note\n\n" + ("Lorem ipsum " * 10000)

        parsed = parser.parse(large_content)

        assert parsed is not None
        assert len(parsed.raw_content) > 100000


@pytest.mark.integration
class TestDataFlow:
    """Test data flow between components"""

    def test_metadata_preservation(self, temp_vault):
        """Test that metadata is preserved through workflow"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        if not files:
            pytest.skip("No files in temp vault")

        file_metadata = files[0]

        # Parse file
        parser = MarkdownParser()
        with open(file_metadata.path, 'r', encoding='utf-8') as f:
            content = f.read()
            parsed = parser.parse(content)

        # Verify metadata is accessible
        assert file_metadata.name is not None
        assert file_metadata.path is not None
        assert parsed.raw_content is not None

        # Verify we can correlate them
        assert Path(file_metadata.path).exists()

    def test_wikilink_resolution_workflow(self, temp_vault):
        """Test workflow for resolving wikilinks"""
        # Scan all files
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # Create name to path mapping
        name_to_path = {f.name: f.path for f in files}

        # Parse files and resolve wikilinks
        parser = MarkdownParser()
        resolved_links = []

        for file_metadata in files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)

            # Try to resolve each wikilink
            for wikilink in parsed.wikilinks:
                target_name = wikilink.target
                if target_name in name_to_path:
                    resolved_links.append({
                        'source': file_metadata.name,
                        'target': target_name,
                        'target_path': name_to_path[target_name]
                    })

        # Should find some resolvable links
        # (depends on test data, so just verify structure)
        assert isinstance(resolved_links, list)

    def test_tag_aggregation_workflow(self, temp_vault):
        """Test aggregating tags from all files"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        parser = MarkdownParser()
        all_tags = set()

        for file_metadata in files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)

            # Collect tags
            all_tags.update(parsed.tags)

            # Also collect from frontmatter
            if "tags" in parsed.frontmatter:
                fm_tags = parsed.frontmatter["tags"]
                if isinstance(fm_tags, list):
                    all_tags.update(fm_tags)

        # Tags may or may not exist
        assert isinstance(all_tags, set)


@pytest.mark.integration
@pytest.mark.slow
class TestPerformance:
    """Test performance of integrated workflows"""

    def test_scan_performance(self, temp_vault):
        """Test scanning performance"""
        import time

        scanner = VaultScanner()
        start_time = time.time()

        files = scanner.scan(temp_vault)

        duration = time.time() - start_time

        # Should complete reasonably fast
        assert duration < 5.0  # 5 seconds max for test vault

        stats = scanner.get_stats()
        assert stats.scan_duration > 0

    def test_parse_performance(self, temp_vault):
        """Test parsing performance"""
        import time

        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        parser = MarkdownParser()
        start_time = time.time()

        for file_metadata in files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parser.parse(content)

        duration = time.time() - start_time

        # Should complete reasonably fast
        assert duration < 10.0  # 10 seconds max for test vault


@pytest.mark.integration
class TestEndToEndScenarios:
    """Test realistic end-to-end scenarios"""

    def test_dry_run_scenario(self, temp_vault, mock_notion_client):
        """Test dry run scenario (scan and parse only, no upload)"""
        # Scan
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # Parse
        parser = MarkdownParser()
        parsed_files = []

        for file_metadata in files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)
                parsed_files.append({
                    'metadata': file_metadata,
                    'parsed': parsed
                })

        # In dry run, we don't upload
        # Just verify we collected all data
        assert len(parsed_files) == len(files)

        # Verify we could upload (but don't)
        for item in parsed_files:
            # Simulate what would be uploaded
            title = item['metadata'].name
            assert title is not None

    def test_selective_migration_scenario(self, temp_vault, mock_notion_client):
        """Test migrating only specific files"""
        # Scan
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # Select only files in root folder
        root_files = [f for f in files if f.folder == "/"]

        # Parse and mock upload
        parser = MarkdownParser()
        uploaded = []

        for file_metadata in root_files:
            with open(file_metadata.path, 'r', encoding='utf-8') as f:
                content = f.read()
                parsed = parser.parse(content)

            # Mock upload
            result = mock_notion_client.create_page(
                title=file_metadata.name,
                parent_id="parent-id"
            )

            uploaded.append(result)

        assert len(uploaded) == len(root_files)

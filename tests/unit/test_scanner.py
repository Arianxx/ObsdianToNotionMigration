"""
Unit Tests for VaultScanner

Tests vault scanning, file filtering, and metadata extraction.
"""

import pytest
import os
from pathlib import Path
from src.scanner.vault_scanner import VaultScanner, FileMetadata, ScanStats


@pytest.mark.unit
class TestVaultScanner:
    """Test VaultScanner functionality"""

    def test_scan_basic(self, temp_vault):
        """Test basic vault scanning"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        assert len(files) > 0
        assert all(isinstance(f, FileMetadata) for f in files)
        assert all(f.path.endswith('.md') for f in files)

    def test_scan_nonexistent_path(self):
        """Test scanning nonexistent path raises error"""
        scanner = VaultScanner()
        with pytest.raises(FileNotFoundError):
            scanner.scan("/nonexistent/path")

    def test_scan_file_not_directory(self, temp_config_file):
        """Test scanning a file (not directory) raises error"""
        scanner = VaultScanner()
        with pytest.raises(NotADirectoryError):
            scanner.scan(temp_config_file)

    def test_exclude_patterns(self, temp_vault):
        """Test that exclude patterns work correctly"""
        scanner = VaultScanner(exclude_patterns=[".obsidian/**"])
        files = scanner.scan(temp_vault)

        # Verify no files from .obsidian directory
        assert all(".obsidian" not in f.path for f in files)

    def test_include_patterns(self, temp_vault):
        """Test that include patterns work correctly"""
        scanner = VaultScanner(include_patterns=["**/*.md"])
        files = scanner.scan(temp_vault)

        # All files should be markdown
        assert all(f.extension == ".md" for f in files)

    def test_file_metadata_extraction(self, temp_vault):
        """Test that file metadata is correctly extracted"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        assert len(files) > 0

        # Check first file metadata
        file = files[0]
        assert file.path is not None
        assert file.name is not None
        assert file.size >= 0
        assert file.modified_at is not None
        assert file.folder is not None
        assert file.hash is not None
        assert len(file.hash) == 32  # MD5 hash length

    def test_folder_structure_preserved(self, temp_vault):
        """Test that folder structure is preserved in metadata"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # Find files in subfolder
        subfolder_files = [f for f in files if "folder" in f.folder]
        assert len(subfolder_files) > 0

        # Check folder paths
        for file in subfolder_files:
            assert file.folder != "/"

    def test_scan_stats(self, temp_vault):
        """Test that scan statistics are collected"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        stats = scanner.get_stats()
        assert isinstance(stats, ScanStats)
        assert stats.total_files == len(files)
        assert stats.total_size > 0
        assert stats.total_folders >= 0
        assert stats.scan_duration >= 0

    def test_scan_stats_size_mb(self, temp_vault):
        """Test size_mb() calculation"""
        scanner = VaultScanner()
        scanner.scan(temp_vault)

        stats = scanner.get_stats()
        size_mb = stats.size_mb()
        assert size_mb >= 0
        assert size_mb == stats.total_size / (1024 * 1024)

    def test_exclude_hidden_directories(self, temp_vault):
        """Test that hidden directories are excluded"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # No files from .obsidian should be included
        assert all(".obsidian" not in f.path for f in files)

    def test_multiple_exclude_patterns(self, temp_vault):
        """Test multiple exclude patterns"""
        # Create additional directories to exclude
        (Path(temp_vault) / ".trash").mkdir()
        (Path(temp_vault) / ".trash" / "deleted.md").write_text("# Deleted")

        scanner = VaultScanner(
            exclude_patterns=[".obsidian/**", ".trash/**"]
        )
        files = scanner.scan(temp_vault)

        # Verify exclusions
        assert all(".obsidian" not in f.path for f in files)
        assert all(".trash" not in f.path for f in files)

    def test_file_hash_consistency(self, temp_vault):
        """Test that file hash is consistent across scans"""
        scanner = VaultScanner()

        # First scan
        files1 = scanner.scan(temp_vault)
        hash_map1 = {f.path: f.hash for f in files1}

        # Second scan
        files2 = scanner.scan(temp_vault)
        hash_map2 = {f.path: f.hash for f in files2}

        # Hashes should be identical
        for path in hash_map1:
            if path in hash_map2:
                assert hash_map1[path] == hash_map2[path]

    def test_empty_vault(self):
        """Test scanning an empty vault"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            scanner = VaultScanner()
            files = scanner.scan(tmpdir)

            assert len(files) == 0
            assert scanner.get_stats().total_files == 0

    def test_nested_folders(self, temp_vault):
        """Test scanning nested folder structure"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # Find nested files
        nested_files = [f for f in files if "subfolder" in f.folder]
        assert len(nested_files) > 0

    def test_file_metadata_str(self, temp_vault):
        """Test FileMetadata __str__ method"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        if files:
            file_str = str(files[0])
            assert files[0].name in file_str
            assert str(files[0].size) in file_str

    def test_custom_include_patterns(self, temp_vault):
        """Test custom include patterns"""
        # Create a non-markdown file
        (Path(temp_vault) / "test.txt").write_text("Not markdown")

        # Only scan markdown files
        scanner = VaultScanner(include_patterns=["**/*.md"])
        files = scanner.scan(temp_vault)

        # Should not include .txt file
        assert all(not f.path.endswith('.txt') for f in files)

    def test_scan_parallel(self, temp_vault):
        """Test parallel scanning"""
        scanner = VaultScanner()
        files = scanner.scan_parallel(temp_vault, max_workers=2)

        assert len(files) > 0
        assert all(isinstance(f, FileMetadata) for f in files)

        # Stats should be updated
        stats = scanner.get_stats()
        assert stats.total_files == len(files)

    def test_scan_parallel_vs_sequential(self, temp_vault):
        """Test that parallel and sequential scans produce same results"""
        scanner1 = VaultScanner()
        files_sequential = scanner1.scan(temp_vault)

        scanner2 = VaultScanner()
        files_parallel = scanner2.scan_parallel(temp_vault)

        # Should find same number of files
        assert len(files_sequential) == len(files_parallel)

        # Should have same file paths (order may differ)
        paths_sequential = sorted([f.path for f in files_sequential])
        paths_parallel = sorted([f.path for f in files_parallel])
        assert paths_sequential == paths_parallel

    def test_pattern_matching(self, temp_vault):
        """Test pattern matching functionality"""
        scanner = VaultScanner()

        # Test various patterns
        assert scanner._match_pattern("note.md", "*.md")
        assert scanner._match_pattern("folder/note.md", "**/*.md")
        assert scanner._match_pattern("folder/subfolder/note.md", "**/*.md")
        assert not scanner._match_pattern("note.txt", "*.md")

    def test_should_exclude_dir(self, temp_vault):
        """Test directory exclusion logic"""
        scanner = VaultScanner(exclude_patterns=[".obsidian/**", "Templates/**"])

        # Should exclude .obsidian
        assert scanner._should_exclude_dir(temp_vault, ".obsidian", temp_vault)

        # Should exclude Templates
        assert scanner._should_exclude_dir(temp_vault, "Templates", temp_vault)

        # Should not exclude normal folders
        assert not scanner._should_exclude_dir(temp_vault, "folder", temp_vault)

    def test_root_folder_files(self, temp_vault):
        """Test files in root folder have correct folder metadata"""
        scanner = VaultScanner(include_patterns=["*.md", "**/*.md"])
        files = scanner.scan(temp_vault)

        # Find files in root
        root_files = [f for f in files if f.folder == "/"]
        assert len(root_files) > 0

    def test_print_stats(self, temp_vault, capsys):
        """Test print_stats output"""
        scanner = VaultScanner()
        scanner.scan(temp_vault)
        scanner.print_stats()

        captured = capsys.readouterr()
        assert "Scan Statistics" in captured.out
        assert "Files:" in captured.out
        assert "Folders:" in captured.out
        assert "Total Size:" in captured.out
        assert "Duration:" in captured.out

    def test_scan_with_file_processing_error(self, temp_vault, capsys):
        """Test scan handles file processing errors gracefully"""
        scanner = VaultScanner()

        # Create a file that will cause processing error
        bad_file = Path(temp_vault) / "bad.md"
        bad_file.write_text("test")

        # Make file unreadable by changing permissions
        import os
        os.chmod(bad_file, 0o000)

        try:
            # Should not raise, but print warning
            files = scanner.scan(temp_vault)

            # Should still return other files
            assert isinstance(files, list)

            # Check warning was printed
            captured = capsys.readouterr()
            # Warning might be printed
        finally:
            # Restore permissions for cleanup
            os.chmod(bad_file, 0o644)

    def test_calculate_hash_consistency(self, temp_vault):
        """Test hash calculation is consistent"""
        scanner = VaultScanner()

        # Create test file
        test_file = Path(temp_vault) / "test.md"
        test_file.write_text("consistent content")

        # Calculate hash twice
        hash1 = scanner._calculate_hash(str(test_file))
        hash2 = scanner._calculate_hash(str(test_file))

        # Should be identical
        assert hash1 == hash2
        assert len(hash1) == 32  # MD5 hash length

    def test_scan_with_symlinks(self, temp_vault):
        """Test scan handles symbolic links"""
        scanner = VaultScanner()

        # Create a file and a symlink to it
        real_file = Path(temp_vault) / "real.md"
        real_file.write_text("# Real File")

        link_file = Path(temp_vault) / "link.md"
        try:
            link_file.symlink_to(real_file)

            # Scan should handle symlinks
            files = scanner.scan(temp_vault)

            # Should find files (behavior depends on implementation)
            assert isinstance(files, list)
        except OSError:
            # Symlinks might not be supported on all systems
            pass

    def test_scan_large_vault_performance(self):
        """Test scan performance with many files"""
        import time
        import tempfile

        # Create a fresh temp directory for this test
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create many files
            for i in range(50):
                (Path(tmpdir) / f"note{i}.md").write_text(f"# Note {i}")

            scanner = VaultScanner(
                include_patterns=["*.md", "**/*.md"]  # Include root level files
            )

            start = time.time()
            files = scanner.scan(tmpdir)
            duration = time.time() - start

            # Should complete in reasonable time
            assert len(files) == 50
            assert duration < 5.0  # Should be fast
            assert scanner.stats.scan_duration < 5.0

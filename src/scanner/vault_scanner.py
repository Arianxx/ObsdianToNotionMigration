"""
Vault Scanner Module

This module provides functionality to scan an Obsidian vault directory,
collect metadata about all Markdown files, and provide statistics about the scan.
"""

from dataclasses import dataclass
from typing import List, Optional
from pathlib import Path
from datetime import datetime
import hashlib
import os
import time


@dataclass
class FileMetadata:
    """File metadata for a single Markdown file in the vault"""
    path: str                    # Absolute path
    name: str                    # File name (without extension)
    size: int                    # File size in bytes
    modified_at: datetime        # Last modification time
    folder: str                  # Folder path relative to vault
    hash: str                    # MD5 hash
    extension: str = ".md"       # File extension

    def __str__(self) -> str:
        return f"{self.name} ({self.size} bytes, {self.folder})"


@dataclass
class ScanStats:
    """Scanning statistics"""
    total_files: int = 0
    total_size: int = 0
    total_folders: int = 0
    scan_duration: float = 0.0

    def size_mb(self) -> float:
        """Return total size in MB"""
        return self.total_size / (1024 * 1024)


class VaultScanner:
    """
    Vault Scanner

    Scans an Obsidian vault directory and collects metadata about all Markdown files.
    Supports include/exclude patterns for filtering files and directories.
    """

    def __init__(
        self,
        include_patterns: Optional[List[str]] = None,
        exclude_patterns: Optional[List[str]] = None
    ):
        """
        Initialize the scanner

        Args:
            include_patterns: Include patterns (default: ["**/*.md"])
            exclude_patterns: Exclude patterns (default: [".obsidian/**", ".trash/**"])
        """
        self.include_patterns = include_patterns or ["**/*.md"]
        self.exclude_patterns = exclude_patterns or [
            ".obsidian/**",
            ".trash/**",
            "Templates/**",
            ".git/**"
        ]
        self.stats = ScanStats()

    def scan(self, vault_path: str) -> List[FileMetadata]:
        """
        Scan the vault

        Args:
            vault_path: Vault root directory path

        Returns:
            List of file metadata

        Raises:
            FileNotFoundError: Vault path does not exist
            NotADirectoryError: Vault path is not a directory
        """
        start_time = time.time()

        vault_path_obj = Path(vault_path)

        # Validate path
        if not vault_path_obj.exists():
            raise FileNotFoundError(f"Vault path does not exist: {vault_path}")
        if not vault_path_obj.is_dir():
            raise NotADirectoryError(f"Vault path is not a directory: {vault_path}")

        files = []
        folders = set()
        processed_count = 0

        print(f"Scanning vault: {vault_path}")
        print("This may take a while for large vaults or iCloud-synced folders...")

        # Traverse directory
        for root, dirs, filenames in os.walk(vault_path):
            # Filter directories (modifying dirs affects os.walk behavior)
            dirs[:] = [d for d in dirs if not self._should_exclude_dir(root, d, vault_path)]

            for filename in filenames:
                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, vault_path)

                # Check if should include
                if self._should_include(rel_path):
                    try:
                        metadata = self._extract_metadata(file_path, vault_path)
                        files.append(metadata)
                        folders.add(metadata.folder)
                        processed_count += 1

                        # Print progress every 10 files
                        if processed_count % 10 == 0:
                            print(f"  Processed {processed_count} files...")
                    except Exception as e:
                        print(f"Warning: Failed to process {file_path}: {e}")

        print(f"Scan complete: Found {len(files)} markdown files in {len(folders)} folders")

        # Update statistics
        self.stats.total_files = len(files)
        self.stats.total_size = sum(f.size for f in files)
        self.stats.total_folders = len(folders)
        self.stats.scan_duration = time.time() - start_time

        return files

    def _should_include(self, rel_path: str) -> bool:
        """
        Check if file should be included

        Args:
            rel_path: Path relative to vault

        Returns:
            Whether to include the file
        """
        # Check exclude patterns
        for pattern in self.exclude_patterns:
            if self._match_pattern(rel_path, pattern):
                return False

        # Check include patterns
        for pattern in self.include_patterns:
            if self._match_pattern(rel_path, pattern):
                return True

        return False

    def _should_exclude_dir(self, root: str, dirname: str, vault_path: str) -> bool:
        """
        Check if directory should be excluded

        Args:
            root: Current directory
            dirname: Subdirectory name
            vault_path: Vault root path

        Returns:
            Whether to exclude the directory
        """
        dir_path = os.path.join(root, dirname)
        rel_path = os.path.relpath(dir_path, vault_path)

        # Exclude hidden directories
        if dirname.startswith('.'):
            return True

        # Check exclude patterns
        for pattern in self.exclude_patterns:
            # Directory pattern matching
            if self._match_pattern(rel_path, pattern.rstrip('/**')):
                return True

        return False

    def _match_pattern(self, path: str, pattern: str) -> bool:
        """
        Match path pattern

        Supports glob patterns:
        - * matches any characters (excluding /)
        - ** matches any characters (including /)
        - ? matches single character

        Args:
            path: File path
            pattern: Match pattern

        Returns:
            Whether the path matches the pattern
        """
        # Use pathlib's match method
        return Path(path).match(pattern)

    def _extract_metadata(self, file_path: str, vault_path: str) -> FileMetadata:
        """
        Extract file metadata

        Args:
            file_path: File absolute path
            vault_path: Vault root path

        Returns:
            FileMetadata
        """
        path_obj = Path(file_path)
        stat = path_obj.stat()

        # Calculate relative path
        rel_path = os.path.relpath(file_path, vault_path)
        folder = os.path.dirname(rel_path)
        if folder == "":
            folder = "/"

        # File name (without extension)
        name = path_obj.stem

        # Calculate hash
        file_hash = self._calculate_hash(file_path)

        return FileMetadata(
            path=str(path_obj.resolve()),
            name=name,
            size=stat.st_size,
            modified_at=datetime.fromtimestamp(stat.st_mtime),
            folder=folder,
            hash=file_hash,
            extension=path_obj.suffix
        )

    def _calculate_hash(self, file_path: str) -> str:
        """
        Calculate file MD5 hash

        Args:
            file_path: File path

        Returns:
            MD5 hash string
        """
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            # Read in chunks (avoid memory issues with large files)
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def get_stats(self) -> ScanStats:
        """Get scan statistics"""
        return self.stats

    def print_stats(self) -> None:
        """Print scan statistics"""
        print(f"\n📊 Scan Statistics:")
        print(f"  Files: {self.stats.total_files}")
        print(f"  Folders: {self.stats.total_folders}")
        print(f"  Total Size: {self.stats.size_mb():.2f} MB")
        print(f"  Duration: {self.stats.scan_duration:.2f}s")

    def scan_parallel(self, vault_path: str, max_workers: int = 4) -> List[FileMetadata]:
        """
        Parallel scan (for large vaults)

        Args:
            vault_path: Vault path
            max_workers: Maximum number of worker threads

        Returns:
            List of file metadata
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed

        start_time = time.time()

        vault_path_obj = Path(vault_path)

        # Validate path
        if not vault_path_obj.exists():
            raise FileNotFoundError(f"Vault path does not exist: {vault_path}")
        if not vault_path_obj.is_dir():
            raise NotADirectoryError(f"Vault path is not a directory: {vault_path}")

        all_files = []

        # Collect all file paths
        for root, dirs, filenames in os.walk(vault_path):
            dirs[:] = [d for d in dirs if not self._should_exclude_dir(root, d, vault_path)]
            for filename in filenames:
                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, vault_path)
                if self._should_include(rel_path):
                    all_files.append(file_path)

        # Parallel metadata extraction
        files = []
        folders = set()
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self._extract_metadata, fp, vault_path): fp
                for fp in all_files
            }

            for future in as_completed(futures):
                try:
                    metadata = future.result()
                    files.append(metadata)
                    folders.add(metadata.folder)
                except Exception as e:
                    file_path = futures[future]
                    print(f"Warning: Failed to process {file_path}: {e}")

        # Update statistics
        self.stats.total_files = len(files)
        self.stats.total_size = sum(f.size for f in files)
        self.stats.total_folders = len(folders)
        self.stats.scan_duration = time.time() - start_time

        return files

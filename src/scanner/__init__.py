"""
Scanner Module

Provides functionality for scanning Obsidian vaults and collecting file metadata.
"""

from .vault_scanner import VaultScanner, FileMetadata, ScanStats

__all__ = ['VaultScanner', 'FileMetadata', 'ScanStats']

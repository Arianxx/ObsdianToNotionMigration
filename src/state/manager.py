"""
State Manager Module

This module provides persistent state management for the migration process,
supporting checkpoint recovery and progress tracking.
"""

import sqlite3
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path


class StateManager:
    """State manager for migration process"""

    def __init__(self, db_path: str):
        """
        Initialize state manager with database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_database()

    def _init_database(self):
        """Initialize database schema"""
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS migrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                status TEXT CHECK(status IN ('in_progress', 'completed', 'failed')),
                phase TEXT DEFAULT 'not_started',
                vault_path TEXT NOT NULL,
                notion_parent_id TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                migration_id INTEGER NOT NULL,
                file_path TEXT NOT NULL UNIQUE,
                file_hash TEXT NOT NULL,
                notion_page_id TEXT,
                status TEXT CHECK(status IN ('pending', 'processing', 'completed', 'failed')),
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (migration_id) REFERENCES migrations(id)
            );

            CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                local_path TEXT NOT NULL UNIQUE,
                file_hash TEXT NOT NULL,
                notion_upload_id TEXT,
                file_size INTEGER,
                status TEXT CHECK(status IN ('pending', 'uploaded', 'failed')),
                uploaded_at TIMESTAMP,
                UNIQUE(file_hash)
            );

            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_file_id INTEGER NOT NULL,
                target_note_name TEXT NOT NULL,
                target_page_id TEXT,
                resolved BOOLEAN DEFAULT 0,
                FOREIGN KEY (source_file_id) REFERENCES files(id)
            );

            CREATE TABLE IF NOT EXISTS page_mappings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                migration_id INTEGER NOT NULL,
                file_path TEXT NOT NULL,
                note_name TEXT NOT NULL,
                page_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (migration_id) REFERENCES migrations(id)
            );

            CREATE INDEX IF NOT EXISTS idx_files_status ON files(status);
            CREATE INDEX IF NOT EXISTS idx_files_migration ON files(migration_id);
            CREATE INDEX IF NOT EXISTS idx_images_hash ON images(file_hash);
        """)
        self.conn.commit()

    def create_migration(self, vault_path: str, notion_parent_id: str) -> int:
        """
        Create a new migration record.

        Args:
            vault_path: Path to Obsidian vault
            notion_parent_id: Notion parent page ID

        Returns:
            Migration ID
        """
        cursor = self.conn.execute("""
            INSERT INTO migrations (vault_path, notion_parent_id, status)
            VALUES (?, ?, 'in_progress')
        """, (vault_path, notion_parent_id))
        self.conn.commit()
        return cursor.lastrowid

    def save_file_metadata(self, migration_id: int, file_metadata) -> None:
        """
        Save file metadata to database.

        Args:
            migration_id: Migration ID
            file_metadata: File metadata object with path and hash attributes
        """
        self.conn.execute("""
            INSERT OR REPLACE INTO files (migration_id, file_path, file_hash, status)
            VALUES (?, ?, ?, 'pending')
        """, (migration_id, file_metadata.path, file_metadata.hash))
        self.conn.commit()

    def mark_file_completed(self, file_path: str, page_id: str) -> None:
        """
        Mark a file as completed.

        Args:
            file_path: Path to the file
            page_id: Notion page ID
        """
        self.conn.execute("""
            UPDATE files SET status = 'completed', notion_page_id = ?, updated_at = ?
            WHERE file_path = ?
        """, (page_id, datetime.now(), file_path))
        self.conn.commit()

    def mark_file_failed(self, file_path: str, error: str) -> None:
        """
        Mark a file as failed.

        Args:
            file_path: Path to the file
            error: Error message
        """
        self.conn.execute("""
            UPDATE files SET status = 'failed', error_message = ?, updated_at = ?
            WHERE file_path = ?
        """, (error, datetime.now(), file_path))
        self.conn.commit()

    def get_pending_files(self, migration_id: int) -> List[str]:
        """
        Get list of pending files.

        Args:
            migration_id: Migration ID

        Returns:
            List of file paths
        """
        cursor = self.conn.execute("""
            SELECT file_path FROM files
            WHERE migration_id = ? AND status = 'pending'
        """, (migration_id,))
        return [row[0] for row in cursor.fetchall()]

    def get_migration_stats(self, migration_id: int) -> Dict:
        """
        Get migration statistics.

        Args:
            migration_id: Migration ID

        Returns:
            Dictionary with migration statistics
        """
        cursor = self.conn.execute("""
            SELECT
                COUNT(*) as total_files,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as successful_files,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_files
            FROM files WHERE migration_id = ?
        """, (migration_id,))
        row = cursor.fetchone()

        # Get image stats
        img_cursor = self.conn.execute("""
            SELECT
                COUNT(*) as total_images,
                SUM(CASE WHEN status = 'uploaded' THEN 1 ELSE 0 END) as uploaded_images,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_images
            FROM images
        """)
        img_row = img_cursor.fetchone()

        # Get error messages
        error_cursor = self.conn.execute("""
            SELECT file_path, error_message
            FROM files
            WHERE migration_id = ? AND status = 'failed' AND error_message IS NOT NULL
        """, (migration_id,))
        errors = [{"file": row[0], "error": row[1]} for row in error_cursor.fetchall()]

        return {
            "total_files": row[0] or 0,
            "successful_files": row[1] or 0,
            "failed_files": row[2] or 0,
            "skipped_files": 0,
            "total_images": img_row[0] or 0,
            "uploaded_images": img_row[1] or 0,
            "failed_images": img_row[2] or 0,
            "total_links": 0,
            "resolved_links": 0,
            "broken_links": [],
            "errors": errors,
            "api_calls": 0
        }

    def update_phase(self, migration_id: int, phase) -> None:
        """
        Update migration phase.

        Args:
            migration_id: Migration ID
            phase: MigrationPhase enum value
        """
        self.conn.execute("""
            UPDATE migrations SET phase = ?
            WHERE id = ?
        """, (phase.value, migration_id))
        self.conn.commit()

    def get_current_phase(self, migration_id: int):
        """
        Get current migration phase.

        Args:
            migration_id: Migration ID

        Returns:
            MigrationPhase enum value
        """
        from ..orchestrator.orchestrator import MigrationPhase

        cursor = self.conn.execute("""
            SELECT phase FROM migrations WHERE id = ?
        """, (migration_id,))
        row = cursor.fetchone()
        if row:
            return MigrationPhase(row[0])
        return MigrationPhase.NOT_STARTED

    def save_page_mapping(self, file_path: str, page_id: str) -> None:
        """
        Save page mapping.

        Args:
            file_path: File path
            page_id: Notion page ID
        """
        import os
        note_name = os.path.basename(file_path).replace('.md', '')

        # Get migration_id from file
        cursor = self.conn.execute("""
            SELECT migration_id FROM files WHERE file_path = ?
        """, (file_path,))
        row = cursor.fetchone()
        if row:
            migration_id = row[0]
            self.conn.execute("""
                INSERT OR REPLACE INTO page_mappings (migration_id, file_path, note_name, page_id)
                VALUES (?, ?, ?, ?)
            """, (migration_id, file_path, note_name, page_id))
            self.conn.commit()

    def save_image_upload(self, image_path: str, upload_id: str) -> None:
        """
        Save image upload record.

        Args:
            image_path: Local image path
            upload_id: Notion upload ID
        """
        import hashlib
        import os

        # Calculate hash
        file_hash = ""
        file_size = 0
        if os.path.exists(image_path):
            with open(image_path, 'rb') as f:
                file_hash = hashlib.md5(f.read()).hexdigest()
            file_size = os.path.getsize(image_path)

        self.conn.execute("""
            INSERT OR REPLACE INTO images (local_path, file_hash, notion_upload_id, file_size, status, uploaded_at)
            VALUES (?, ?, ?, ?, 'uploaded', ?)
        """, (image_path, file_hash, upload_id, file_size, datetime.now()))
        self.conn.commit()

    def save_parsed_content(self, file_path: str, parsed) -> None:
        """
        Save parsed content (placeholder - could store in separate table if needed).

        Args:
            file_path: File path
            parsed: ParsedContent object
        """
        # For now, just mark as processing
        # In a full implementation, could serialize and store parsed content
        pass

    def get_parsed_content(self, file_path: str):
        """
        Get parsed content (placeholder).

        Args:
            file_path: File path

        Returns:
            ParsedContent or None
        """
        # For now, return None - would need to deserialize from database
        return None

    def get_incomplete_migration(self) -> Optional[int]:
        """
        Get incomplete migration ID.

        Returns:
            Migration ID or None
        """
        cursor = self.conn.execute("""
            SELECT id FROM migrations
            WHERE status = 'in_progress'
            ORDER BY started_at DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        return row[0] if row else None

    def get_migration_start_time(self, migration_id: int) -> datetime:
        """
        Get migration start time.

        Args:
            migration_id: Migration ID

        Returns:
            Start time
        """
        cursor = self.conn.execute("""
            SELECT started_at FROM migrations WHERE id = ?
        """, (migration_id,))
        row = cursor.fetchone()
        if row:
            return datetime.fromisoformat(row[0])
        return datetime.now()

    def get_page_mappings(self, migration_id: int) -> Dict[str, str]:
        """
        Get page mappings.

        Args:
            migration_id: Migration ID

        Returns:
            Dict of {note_name: page_id}
        """
        cursor = self.conn.execute("""
            SELECT note_name, page_id FROM page_mappings
            WHERE migration_id = ?
        """, (migration_id,))
        return {row[0]: row[1] for row in cursor.fetchall()}

    def get_image_uploads(self, migration_id: int) -> Dict[str, str]:
        """
        Get image uploads.

        Args:
            migration_id: Migration ID

        Returns:
            Dict of {local_path: upload_id}
        """
        cursor = self.conn.execute("""
            SELECT local_path, notion_upload_id FROM images
            WHERE status = 'uploaded'
        """)
        return {row[0]: row[1] for row in cursor.fetchall()}

    def get_image_upload(self, local_path: str) -> Optional[str]:
        """
        Get upload ID for a specific image.

        Args:
            local_path: Local image path

        Returns:
            Upload ID if found, None otherwise
        """
        cursor = self.conn.execute("""
            SELECT notion_upload_id FROM images
            WHERE local_path = ? AND status = 'uploaded'
            LIMIT 1
        """, (local_path,))
        row = cursor.fetchone()
        return row[0] if row else None

    def get_scanned_files(self, migration_id: int) -> List:
        """
        Get scanned files.

        Args:
            migration_id: Migration ID

        Returns:
            List of file metadata
        """
        # Would need to reconstruct FileMetadata objects from database
        # For now, return empty list
        return []

    def get_created_pages(self, migration_id: int) -> List[str]:
        """
        Get created page IDs.

        Args:
            migration_id: Migration ID

        Returns:
            List of page IDs
        """
        cursor = self.conn.execute("""
            SELECT page_id FROM page_mappings
            WHERE migration_id = ?
        """, (migration_id,))
        return [row[0] for row in cursor.fetchall()]

    def delete_migration(self, migration_id: int, keep_images: bool = True) -> None:
        """
        Delete migration record.

        Args:
            migration_id: Migration ID
            keep_images: Whether to keep image upload records (default: True)
        """
        self.conn.execute("""
            DELETE FROM page_mappings WHERE migration_id = ?
        """, (migration_id,))
        self.conn.execute("""
            DELETE FROM files WHERE migration_id = ?
        """, (migration_id,))

        # Only delete images if explicitly requested
        if not keep_images:
            self.conn.execute("""
                DELETE FROM images
            """)

        self.conn.execute("""
            DELETE FROM migrations WHERE id = ?
        """, (migration_id,))
        self.conn.commit()

    def get_last_migration_id(self) -> Optional[int]:
        """
        Get the ID of the last completed full migration (not retry)

        Returns:
            Migration ID or None if no migrations exist
        """
        # First, try to find the EARLIEST migration with failed or pending files
        # (This is the original migration that needs retry)
        cursor = self.conn.execute("""
            SELECT DISTINCT migration_id FROM files
            WHERE status IN ('failed', 'pending')
            ORDER BY migration_id ASC
            LIMIT 1
        """)
        row = cursor.fetchone()
        if row:
            return row[0]

        # If no failed/pending files, return the last migration
        cursor = self.conn.execute("""
            SELECT id FROM migrations
            ORDER BY started_at DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        return row['id'] if row else None

    def get_failed_files(self, migration_id: int) -> List[Dict]:
        """
        Get all failed or pending files from a migration

        Args:
            migration_id: Migration ID

        Returns:
            List of failed/pending file records with file_path, file_hash, notion_page_id, error_message
        """
        cursor = self.conn.execute("""
            SELECT file_path, file_hash, notion_page_id, error_message
            FROM files
            WHERE migration_id = ? AND status IN ('failed', 'pending')
        """, (migration_id,))

        return [dict(row) for row in cursor.fetchall()]

    def get_page_id_by_file_path(self, file_path: str) -> Optional[str]:
        """
        Get the Notion page ID for a file from any previous migration
        This searches across all migrations to find the most recent page ID

        Args:
            file_path: Path to the file

        Returns:
            Notion page ID if found, None otherwise
        """
        cursor = self.conn.execute("""
            SELECT notion_page_id
            FROM files
            WHERE file_path = ? AND notion_page_id IS NOT NULL
            ORDER BY migration_id DESC
            LIMIT 1
        """, (file_path,))

        row = cursor.fetchone()
        return row['notion_page_id'] if row else None

    def get_files_by_names(self, migration_id: int, file_names: List[str]) -> List[Dict]:
        """
        Get files by their names (stems) from any migration
        This is used for targeted retry of specific files
        Searches across ALL file statuses (completed, failed, pending) and ALL migrations
        Returns the most recent version of each file

        Args:
            migration_id: Migration ID (not used, kept for compatibility)
            file_names: List of file names (with or without extension, e.g., ["2021年2月.md", "2022年3月"])

        Returns:
            List of file records with file_path, file_hash, notion_page_id, error_message, status
        """
        # Extract stems from file names (remove extensions if present)
        stems = [Path(name).stem for name in file_names]

        results = []
        for stem in stems:
            # Find the most recent version of this file across all migrations
            cursor = self.conn.execute("""
                SELECT file_path, file_hash, notion_page_id, error_message, status
                FROM files
                WHERE file_path LIKE ?
                ORDER BY migration_id DESC
                LIMIT 1
            """, (f"%/{stem}.md",))

            row = cursor.fetchone()
            if row:
                results.append(dict(row))

        return results

    def clear_image_uploads_for_file(self, file_path: str) -> None:
        """
        Clear image upload records for a specific file
        This is used when retrying failed files to force re-upload of expired images

        Args:
            file_path: Path to the file
        """
        # Note: This is a simplified implementation
        # In a more sophisticated version, we would track which images belong to which files
        # For now, we'll just mark all images as pending to force re-upload
        self.conn.execute("""
            UPDATE images SET status = 'pending', notion_upload_id = NULL
            WHERE status = 'uploaded'
        """)
        self.conn.commit()

    def checkpoint(self) -> None:
        """Save checkpoint by committing current transaction"""
        self.conn.commit()

    def close(self):
        """Close database connection"""
        self.conn.close()

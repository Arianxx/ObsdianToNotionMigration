"""
Unit Tests for StateManager

Tests state management, database operations, migration tracking,
and checkpoint recovery functionality.
"""

import pytest
import tempfile
import os
from datetime import datetime
from pathlib import Path
from src.state.manager import StateManager
from src.scanner.vault_scanner import FileMetadata


@pytest.mark.unit
class TestStateManager:
    """Test StateManager functionality"""

    @pytest.fixture
    def state_manager(self, temp_state_db):
        """Create state manager with temporary database"""
        manager = StateManager(temp_state_db)
        yield manager
        manager.close()

    def test_init_state_manager(self, temp_state_db):
        """Test initializing state manager"""
        manager = StateManager(temp_state_db)

        assert manager.conn is not None
        assert os.path.exists(temp_state_db)

        manager.close()

    def test_database_schema_created(self, state_manager):
        """Test that database schema is created"""
        # Check that tables exist
        cursor = state_manager.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = [row[0] for row in cursor.fetchall()]

        assert "migrations" in tables
        assert "files" in tables
        assert "images" in tables
        assert "links" in tables
        assert "page_mappings" in tables

    def test_create_migration(self, state_manager):
        """Test creating a new migration record"""
        migration_id = state_manager.create_migration(
            vault_path="/test/vault",
            notion_parent_id="parent-id-123"
        )

        assert migration_id is not None
        assert migration_id > 0

        # Verify migration was created
        cursor = state_manager.conn.execute(
            "SELECT * FROM migrations WHERE id = ?",
            (migration_id,)
        )
        row = cursor.fetchone()
        assert row is not None
        assert row["vault_path"] == "/test/vault"
        assert row["notion_parent_id"] == "parent-id-123"
        assert row["status"] == "in_progress"

    def test_save_file_metadata(self, state_manager):
        """Test saving file metadata"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        file_meta = FileMetadata(
            path="/vault/note.md",
            name="note.md",
            size=1024,
            modified_at=datetime.now(),
            folder="/",
            extension=".md",
            hash="abc123"
        )

        state_manager.save_file_metadata(migration_id, file_meta)

        # Verify file was saved
        cursor = state_manager.conn.execute(
            "SELECT * FROM files WHERE file_path = ?",
            (file_meta.path,)
        )
        row = cursor.fetchone()
        assert row is not None
        assert row["file_hash"] == "abc123"
        assert row["status"] == "pending"

    def test_mark_file_completed(self, state_manager):
        """Test marking file as completed"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        file_meta = FileMetadata(
            path="/vault/note.md",
            name="note.md",
            size=1024,
            modified_at=datetime.now(),
            folder="/",
            extension=".md",
            hash="abc123"
        )

        state_manager.save_file_metadata(migration_id, file_meta)
        state_manager.mark_file_completed("/vault/note.md", "page-id-123")

        # Verify status updated
        cursor = state_manager.conn.execute(
            "SELECT status, notion_page_id FROM files WHERE file_path = ?",
            ("/vault/note.md",)
        )
        row = cursor.fetchone()
        assert row["status"] == "completed"
        assert row["notion_page_id"] == "page-id-123"

    def test_mark_file_failed(self, state_manager):
        """Test marking file as failed"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        file_meta = FileMetadata(
            path="/vault/note.md",
            name="note.md",
            size=1024,
            modified_at=datetime.now(),
            folder="/",
            extension=".md",
            hash="abc123"
        )

        state_manager.save_file_metadata(migration_id, file_meta)
        state_manager.mark_file_failed("/vault/note.md", "Test error message")

        # Verify status updated
        cursor = state_manager.conn.execute(
            "SELECT status, error_message FROM files WHERE file_path = ?",
            ("/vault/note.md",)
        )
        row = cursor.fetchone()
        assert row["status"] == "failed"
        assert row["error_message"] == "Test error message"

    def test_get_pending_files(self, state_manager):
        """Test getting list of pending files"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Add multiple files
        for i in range(3):
            file_meta = FileMetadata(
                path=f"/vault/note{i}.md",
                name=f"note{i}.md",
                size=1024,
                modified_at=datetime.now(),
                folder="/",
                extension=".md",
                hash=f"hash{i}"
            )
            state_manager.save_file_metadata(migration_id, file_meta)

        # Mark one as completed
        state_manager.mark_file_completed("/vault/note0.md", "page-id")

        # Get pending files
        pending = state_manager.get_pending_files(migration_id)

        assert len(pending) == 2
        assert "/vault/note1.md" in pending
        assert "/vault/note2.md" in pending
        assert "/vault/note0.md" not in pending

    def test_get_migration_stats(self, state_manager):
        """Test getting migration statistics"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Add files with different statuses
        for i in range(5):
            file_meta = FileMetadata(
                path=f"/vault/note{i}.md",
                name=f"note{i}.md",
                size=1024,
                modified_at=datetime.now(),
                folder="/",
                extension=".md",
                hash=f"hash{i}"
            )
            state_manager.save_file_metadata(migration_id, file_meta)

        # Mark some as completed
        state_manager.mark_file_completed("/vault/note0.md", "page-id-0")
        state_manager.mark_file_completed("/vault/note1.md", "page-id-1")

        # Mark some as failed
        state_manager.mark_file_failed("/vault/note2.md", "Error")

        # Get stats
        stats = state_manager.get_migration_stats(migration_id)

        assert stats["total_files"] == 5
        assert stats["successful_files"] == 2
        assert stats["failed_files"] == 1
        assert len(stats["errors"]) == 1

    def test_update_phase(self, state_manager):
        """Test updating migration phase"""
        from src.orchestrator.orchestrator import MigrationPhase

        migration_id = state_manager.create_migration("/vault", "parent-id")

        state_manager.update_phase(migration_id, MigrationPhase.SCANNING)

        # Verify phase updated
        cursor = state_manager.conn.execute(
            "SELECT phase FROM migrations WHERE id = ?",
            (migration_id,)
        )
        row = cursor.fetchone()
        assert row["phase"] == "scanning"

    def test_get_current_phase(self, state_manager):
        """Test getting current migration phase"""
        from src.orchestrator.orchestrator import MigrationPhase

        migration_id = state_manager.create_migration("/vault", "parent-id")
        state_manager.update_phase(migration_id, MigrationPhase.PARSING)

        phase = state_manager.get_current_phase(migration_id)

        assert phase == MigrationPhase.PARSING

    def test_save_page_mapping(self, state_manager):
        """Test saving page mapping"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        file_meta = FileMetadata(
            path="/vault/note.md",
            name="note.md",
            size=1024,
            modified_at=datetime.now(),
            folder="/",
            extension=".md",
            hash="abc123"
        )
        state_manager.save_file_metadata(migration_id, file_meta)

        state_manager.save_page_mapping("/vault/note.md", "page-id-123")

        # Verify mapping saved
        cursor = state_manager.conn.execute(
            "SELECT * FROM page_mappings WHERE file_path = ?",
            ("/vault/note.md",)
        )
        row = cursor.fetchone()
        assert row is not None
        assert row["note_name"] == "note"
        assert row["page_id"] == "page-id-123"

    def test_save_image_upload(self, state_manager, temp_image):
        """Test saving image upload record"""
        state_manager.save_image_upload(temp_image, "upload-id-123")

        # Verify image saved
        cursor = state_manager.conn.execute(
            "SELECT * FROM images WHERE local_path = ?",
            (temp_image,)
        )
        row = cursor.fetchone()
        assert row is not None
        assert row["notion_upload_id"] == "upload-id-123"
        assert row["status"] == "uploaded"

    def test_get_incomplete_migration(self, state_manager):
        """Test getting incomplete migration"""
        # Create migration
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Get incomplete migration
        incomplete_id = state_manager.get_incomplete_migration()

        assert incomplete_id == migration_id

    def test_get_incomplete_migration_none(self, state_manager):
        """Test getting incomplete migration when none exists"""
        incomplete_id = state_manager.get_incomplete_migration()

        assert incomplete_id is None

    def test_get_migration_start_time(self, state_manager):
        """Test getting migration start time"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        start_time = state_manager.get_migration_start_time(migration_id)

        assert isinstance(start_time, datetime)
        assert start_time <= datetime.now()

    def test_get_page_mappings(self, state_manager):
        """Test getting page mappings"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Add files and mappings
        for i in range(3):
            file_meta = FileMetadata(
                path=f"/vault/note{i}.md",
                name=f"note{i}.md",
                size=1024,
                modified_at=datetime.now(),
                folder="/",
                extension=".md",
                hash=f"hash{i}"
            )
            state_manager.save_file_metadata(migration_id, file_meta)
            state_manager.save_page_mapping(f"/vault/note{i}.md", f"page-id-{i}")

        mappings = state_manager.get_page_mappings(migration_id)

        assert len(mappings) == 3
        assert mappings[f"note0"] == "page-id-0"
        assert mappings[f"note1"] == "page-id-1"
        assert mappings[f"note2"] == "page-id-2"

    def test_get_image_uploads(self, state_manager, temp_image):
        """Test getting image uploads"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Save image uploads
        state_manager.save_image_upload(temp_image, "upload-id-123")

        uploads = state_manager.get_image_uploads(migration_id)

        assert temp_image in uploads
        assert uploads[temp_image] == "upload-id-123"

    def test_get_created_pages(self, state_manager):
        """Test getting created page IDs"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Add files and mappings
        for i in range(3):
            file_meta = FileMetadata(
                path=f"/vault/note{i}.md",
                name=f"note{i}.md",
                size=1024,
                modified_at=datetime.now(),
                folder="/",
                extension=".md",
                hash=f"hash{i}"
            )
            state_manager.save_file_metadata(migration_id, file_meta)
            state_manager.save_page_mapping(f"/vault/note{i}.md", f"page-id-{i}")

        pages = state_manager.get_created_pages(migration_id)

        assert len(pages) == 3
        assert "page-id-0" in pages
        assert "page-id-1" in pages
        assert "page-id-2" in pages

    def test_delete_migration(self, state_manager):
        """Test deleting migration record"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Add some data
        file_meta = FileMetadata(
            path="/vault/note.md",
            name="note.md",
            size=1024,
            modified_at=datetime.now(),
            folder="/",
            extension=".md",
            hash="abc123"
        )
        state_manager.save_file_metadata(migration_id, file_meta)

        # Delete migration
        state_manager.delete_migration(migration_id)

        # Verify migration deleted
        cursor = state_manager.conn.execute(
            "SELECT * FROM migrations WHERE id = ?",
            (migration_id,)
        )
        assert cursor.fetchone() is None

        # Verify files deleted
        cursor = state_manager.conn.execute(
            "SELECT * FROM files WHERE migration_id = ?",
            (migration_id,)
        )
        assert cursor.fetchone() is None

    def test_checkpoint(self, state_manager):
        """Test checkpoint functionality"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        file_meta = FileMetadata(
            path="/vault/note.md",
            name="note.md",
            size=1024,
            modified_at=datetime.now(),
            folder="/",
            extension=".md",
            hash="abc123"
        )
        state_manager.save_file_metadata(migration_id, file_meta)

        # Create checkpoint
        state_manager.checkpoint()

        # Data should be persisted
        cursor = state_manager.conn.execute(
            "SELECT * FROM files WHERE file_path = ?",
            ("/vault/note.md",)
        )
        assert cursor.fetchone() is not None

    def test_close_connection(self, temp_state_db):
        """Test closing database connection"""
        manager = StateManager(temp_state_db)
        manager.close()

        # Connection should be closed
        with pytest.raises(Exception):
            manager.conn.execute("SELECT 1")

    def test_multiple_migrations(self, state_manager):
        """Test handling multiple migrations"""
        # Create multiple migrations
        migration_id1 = state_manager.create_migration("/vault1", "parent-id-1")
        migration_id2 = state_manager.create_migration("/vault2", "parent-id-2")

        assert migration_id1 != migration_id2

        # Each should be independent
        cursor = state_manager.conn.execute("SELECT COUNT(*) FROM migrations")
        count = cursor.fetchone()[0]
        assert count == 2

    def test_save_file_metadata_replace(self, state_manager):
        """Test that saving file metadata replaces existing record"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        file_meta = FileMetadata(
            path="/vault/note.md",
            name="note.md",
            size=1024,
            modified_at=datetime.now(),
            folder="/",
            extension=".md",
            hash="abc123"
        )

        # Save twice
        state_manager.save_file_metadata(migration_id, file_meta)
        state_manager.save_file_metadata(migration_id, file_meta)

        # Should only have one record
        cursor = state_manager.conn.execute(
            "SELECT COUNT(*) FROM files WHERE file_path = ?",
            ("/vault/note.md",)
        )
        count = cursor.fetchone()[0]
        assert count == 1

    def test_get_scanned_files_placeholder(self, state_manager):
        """Test get_scanned_files placeholder implementation"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        files = state_manager.get_scanned_files(migration_id)

        # Currently returns empty list (placeholder)
        assert isinstance(files, list)

    def test_save_parsed_content_placeholder(self, state_manager):
        """Test save_parsed_content placeholder implementation"""
        migration_id = state_manager.create_migration("/vault", "parent-id")

        # Should not raise error (placeholder)
        state_manager.save_parsed_content("/vault/note.md", None)

    def test_get_parsed_content_placeholder(self, state_manager):
        """Test get_parsed_content placeholder implementation"""
        result = state_manager.get_parsed_content("/vault/note.md")

        # Currently returns None (placeholder)
        assert result is None

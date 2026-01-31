"""
Unit Tests for MigrationOrchestrator

Tests orchestration of the complete migration process including scanning,
parsing, uploading, and page creation phases.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch
from src.orchestrator.orchestrator import (
    MigrationOrchestrator,
    MigrationPhase,
    MigrationReport
)
from src.config.manager import Config, NotionConfig, VaultConfig
from src.scanner.vault_scanner import FileMetadata
from src.parser.markdown_parser import ParsedContent


@pytest.mark.unit
class TestMigrationPhase:
    """Test MigrationPhase enum"""

    def test_phase_values(self):
        """Test that all phases have correct values"""
        assert MigrationPhase.NOT_STARTED.value == "not_started"
        assert MigrationPhase.SCANNING.value == "scanning"
        assert MigrationPhase.PARSING.value == "parsing"
        assert MigrationPhase.UPLOADING_IMAGES.value == "uploading_images"
        assert MigrationPhase.CREATING_PAGES.value == "creating_pages"
        assert MigrationPhase.POPULATING_CONTENT.value == "populating_content"
        assert MigrationPhase.VERIFYING.value == "verifying"
        assert MigrationPhase.COMPLETED.value == "completed"
        assert MigrationPhase.FAILED.value == "failed"


@pytest.mark.unit
class TestMigrationReport:
    """Test MigrationReport dataclass"""

    def test_create_report(self):
        """Test creating migration report"""
        report = MigrationReport(
            migration_id=1,
            started_at=datetime.now(),
            completed_at=datetime.now(),
            duration_seconds=120.5,
            phase=MigrationPhase.COMPLETED,
            total_files=10,
            successful_files=8,
            failed_files=2,
            skipped_files=0,
            total_images=5,
            uploaded_images=4,
            failed_images=1,
            total_links=20,
            resolved_links=18,
            broken_links=["link1", "link2"],
            errors=[],
            avg_file_time=12.05,
            api_calls=50
        )

        assert report.migration_id == 1
        assert report.total_files == 10
        assert report.successful_files == 8
        assert report.failed_files == 2

    def test_success_rate(self):
        """Test calculating success rate"""
        report = MigrationReport(
            migration_id=1,
            started_at=datetime.now(),
            completed_at=None,
            duration_seconds=0,
            phase=MigrationPhase.COMPLETED,
            total_files=10,
            successful_files=8,
            failed_files=2,
            skipped_files=0,
            total_images=0,
            uploaded_images=0,
            failed_images=0,
            total_links=0,
            resolved_links=0,
            broken_links=[],
            errors=[],
            avg_file_time=0,
            api_calls=0
        )

        assert report.success_rate() == 0.8

    def test_success_rate_zero_files(self):
        """Test success rate with zero files"""
        report = MigrationReport(
            migration_id=1,
            started_at=datetime.now(),
            completed_at=None,
            duration_seconds=0,
            phase=MigrationPhase.COMPLETED,
            total_files=0,
            successful_files=0,
            failed_files=0,
            skipped_files=0,
            total_images=0,
            uploaded_images=0,
            failed_images=0,
            total_links=0,
            resolved_links=0,
            broken_links=[],
            errors=[],
            avg_file_time=0,
            api_calls=0
        )

        assert report.success_rate() == 0.0

    def test_to_dict(self):
        """Test converting report to dictionary"""
        report = MigrationReport(
            migration_id=1,
            started_at=datetime(2026, 1, 1, 12, 0, 0),
            completed_at=datetime(2026, 1, 1, 13, 0, 0),
            duration_seconds=3600,
            phase=MigrationPhase.COMPLETED,
            total_files=10,
            successful_files=10,
            failed_files=0,
            skipped_files=0,
            total_images=5,
            uploaded_images=5,
            failed_images=0,
            total_links=20,
            resolved_links=20,
            broken_links=[],
            errors=[],
            avg_file_time=360,
            api_calls=50
        )

        report_dict = report.to_dict()

        assert report_dict["migration_id"] == 1
        assert "files" in report_dict
        assert "images" in report_dict
        assert "links" in report_dict
        assert "performance" in report_dict
        assert report_dict["files"]["success_rate"] == "100.00%"


@pytest.mark.unit
class TestMigrationOrchestrator:
    """Test MigrationOrchestrator functionality"""

    @pytest.fixture
    def mock_config(self, temp_vault):
        """Create mock configuration"""
        config = Config(
            notion=NotionConfig(token="secret_test", parent_page_id="parent-id"),
            vault=VaultConfig(path=temp_vault)
        )
        return config

    @pytest.fixture
    def mock_components(self):
        """Create mock components"""
        return {
            "state_manager": Mock(),
            "vault_scanner": Mock(),
            "markdown_parser": Mock(),
            "notion_converter": Mock(),
            "image_uploader": Mock(),
            "notion_client": Mock()
        }

    @pytest.fixture
    def orchestrator(self, mock_config, mock_components):
        """Create orchestrator with mocked components"""
        return MigrationOrchestrator(
            config=mock_config,
            state_manager=mock_components["state_manager"],
            vault_scanner=mock_components["vault_scanner"],
            markdown_parser=mock_components["markdown_parser"],
            notion_converter=mock_components["notion_converter"],
            image_uploader=mock_components["image_uploader"],
            notion_client=mock_components["notion_client"]
        )

    def test_init_orchestrator(self, orchestrator, mock_config):
        """Test initializing orchestrator"""
        assert orchestrator.config == mock_config
        assert orchestrator.state is not None
        assert orchestrator.scanner is not None
        assert orchestrator.parser is not None
        assert orchestrator.converter is not None
        assert orchestrator.uploader is not None
        assert orchestrator.notion is not None

    def test_orchestrator_initial_state(self, orchestrator):
        """Test orchestrator initial state"""
        assert orchestrator.migration_id is None
        assert orchestrator.start_time is None
        assert orchestrator.page_id_map == {}
        assert orchestrator.upload_map == {}

    def test_run_migration_dry_run(self, orchestrator, mock_components):
        """Test running migration in dry run mode"""
        # Mock state manager
        mock_components["state_manager"].create_migration.return_value = 1
        mock_components["state_manager"].get_migration_stats.return_value = {
            "total_files": 0,
            "successful_files": 0,
            "failed_files": 0,
            "skipped_files": 0,
            "total_images": 0,
            "uploaded_images": 0,
            "failed_images": 0,
            "total_links": 0,
            "resolved_links": 0,
            "broken_links": [],
            "errors": [],
            "api_calls": 0
        }
        mock_components["state_manager"].get_migration_start_time.return_value = datetime.now()
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED

        # Mock scanner
        mock_components["vault_scanner"].scan.return_value = []

        # Mock parser
        mock_components["markdown_parser"].parse.return_value = ParsedContent(
            raw_content="",
            body="",
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        report = orchestrator.run_migration(dry_run=True)

        assert isinstance(report, MigrationReport)
        assert report.migration_id == 1
        # In dry run, should stop after parsing
        mock_components["notion_client"].create_page.assert_not_called()

    def test_run_migration_creates_migration_record(self, orchestrator, mock_components):
        """Test that migration record is created"""
        mock_components["state_manager"].create_migration.return_value = 1
        mock_components["state_manager"].get_migration_stats.return_value = {
            "total_files": 0,
            "successful_files": 0,
            "failed_files": 0,
            "skipped_files": 0,
            "total_images": 0,
            "uploaded_images": 0,
            "failed_images": 0,
            "total_links": 0,
            "resolved_links": 0,
            "broken_links": [],
            "errors": [],
            "api_calls": 0
        }
        mock_components["state_manager"].get_migration_start_time.return_value = datetime.now()
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED
        mock_components["vault_scanner"].scan.return_value = []

        orchestrator.run_migration(dry_run=True)

        mock_components["state_manager"].create_migration.assert_called_once()

    def test_phase_scan(self, orchestrator, mock_components):
        """Test scanning phase"""
        # Mock scanner to return files
        mock_files = [
            FileMetadata(
                path="/vault/note1.md",
                name="note1.md",
                size=1024,
                modified_at=datetime.now(),
                folder="/",
                extension=".md",
                hash="hash1"
            ),
            FileMetadata(
                path="/vault/note2.md",
                name="note2.md",
                size=2048,
                modified_at=datetime.now(),
                folder="/",
                extension=".md",
                hash="hash2"
            )
        ]
        mock_components["vault_scanner"].scan.return_value = mock_files

        # Call private method directly for testing
        orchestrator.migration_id = 1
        files = orchestrator._phase_scan()

        assert len(files) == 2
        assert files[0].name == "note1.md"
        assert files[1].name == "note2.md"

    def test_phase_parse(self, orchestrator, mock_components):
        """Test parsing phase"""
        # Mock files
        mock_files = [
            FileMetadata(
                path="/vault/note1.md",
                name="note1.md",
                size=1024,
                modified_at=datetime.now(),
                folder="/",
                extension=".md",
                hash="hash1"
            )
        ]

        # Mock parser
        mock_parsed = ParsedContent(
            raw_content="# Test",
            body="# Test",
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )
        mock_components["markdown_parser"].parse.return_value = mock_parsed

        # Mock file reading
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = "# Test"

            orchestrator.migration_id = 1
            parsed_data = orchestrator._phase_parse(mock_files)

        assert len(parsed_data) == 1
        assert mock_files[0].path in parsed_data

    def test_orchestrator_tracks_migration_id(self, orchestrator, mock_components):
        """Test that orchestrator tracks migration ID"""
        mock_components["state_manager"].create_migration.return_value = 42
        mock_components["state_manager"].get_migration_stats.return_value = {
            "total_files": 0,
            "successful_files": 0,
            "failed_files": 0,
            "skipped_files": 0,
            "total_images": 0,
            "uploaded_images": 0,
            "failed_images": 0,
            "total_links": 0,
            "resolved_links": 0,
            "broken_links": [],
            "errors": [],
            "api_calls": 0
        }
        mock_components["state_manager"].get_migration_start_time.return_value = datetime.now()
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED
        mock_components["vault_scanner"].scan.return_value = []

        orchestrator.run_migration(dry_run=True)

        assert orchestrator.migration_id == 42

    def test_orchestrator_tracks_start_time(self, orchestrator, mock_components):
        """Test that orchestrator tracks start time"""
        mock_components["state_manager"].create_migration.return_value = 1
        mock_components["state_manager"].get_migration_stats.return_value = {
            "total_files": 0,
            "successful_files": 0,
            "failed_files": 0,
            "skipped_files": 0,
            "total_images": 0,
            "uploaded_images": 0,
            "failed_images": 0,
            "total_links": 0,
            "resolved_links": 0,
            "broken_links": [],
            "errors": [],
            "api_calls": 0
        }
        mock_components["state_manager"].get_migration_start_time.return_value = datetime.now()
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED
        mock_components["vault_scanner"].scan.return_value = []

        before = datetime.now()
        orchestrator.run_migration(dry_run=True)
        after = datetime.now()

        assert orchestrator.start_time is not None
        assert before <= orchestrator.start_time <= after

    def test_orchestrator_updates_phase(self, orchestrator, mock_components):
        """Test that orchestrator updates migration phase"""
        mock_components["state_manager"].create_migration.return_value = 1
        mock_components["state_manager"].get_migration_stats.return_value = {
            "total_files": 0,
            "successful_files": 0,
            "failed_files": 0,
            "skipped_files": 0,
            "total_images": 0,
            "uploaded_images": 0,
            "failed_images": 0,
            "total_links": 0,
            "resolved_links": 0,
            "broken_links": [],
            "errors": [],
            "api_calls": 0
        }
        mock_components["state_manager"].get_migration_start_time.return_value = datetime.now()
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED
        mock_components["vault_scanner"].scan.return_value = []

        orchestrator.run_migration(dry_run=True)

        # Should update phase at least twice (SCANNING, PARSING)
        assert mock_components["state_manager"].update_phase.call_count >= 2

    def test_generate_report(self, orchestrator, mock_components):
        """Test generating migration report"""
        orchestrator.migration_id = 1
        orchestrator.start_time = datetime.now()

        mock_components["state_manager"].get_migration_stats.return_value = {
            "total_files": 10,
            "successful_files": 8,
            "failed_files": 2,
            "skipped_files": 0,
            "total_images": 5,
            "uploaded_images": 4,
            "failed_images": 1,
            "total_links": 20,
            "resolved_links": 18,
            "broken_links": ["link1", "link2"],
            "errors": [],
            "api_calls": 50
        }
        mock_components["state_manager"].get_migration_start_time.return_value = orchestrator.start_time
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED

        report = orchestrator._generate_report()

        assert isinstance(report, MigrationReport)
        assert report.migration_id == 1
        assert report.total_files == 10
        assert report.successful_files == 8
        assert report.failed_files == 2

    def test_orchestrator_handles_empty_vault(self, orchestrator, mock_components):
        """Test handling empty vault"""
        mock_components["state_manager"].create_migration.return_value = 1
        mock_components["state_manager"].get_migration_stats.return_value = {
            "total_files": 0,
            "successful_files": 0,
            "failed_files": 0,
            "skipped_files": 0,
            "total_images": 0,
            "uploaded_images": 0,
            "failed_images": 0,
            "total_links": 0,
            "resolved_links": 0,
            "broken_links": [],
            "errors": [],
            "api_calls": 0
        }
        mock_components["state_manager"].get_migration_start_time.return_value = datetime.now()
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED
        mock_components["vault_scanner"].scan.return_value = []

        report = orchestrator.run_migration(dry_run=True)

        assert report.total_files == 0
        assert report.successful_files == 0

    def test_orchestrator_page_id_map(self, orchestrator):
        """Test page ID map initialization"""
        assert isinstance(orchestrator.page_id_map, dict)
        assert len(orchestrator.page_id_map) == 0

    def test_orchestrator_upload_map(self, orchestrator):
        """Test upload map initialization"""
        assert isinstance(orchestrator.upload_map, dict)
        assert len(orchestrator.upload_map) == 0

    def test_orchestrator_with_different_configs(self, mock_components, temp_vault):
        """Test orchestrator with different configurations"""
        config1 = Config(
            notion=NotionConfig(token="secret_token1", parent_page_id="parent1"),
            vault=VaultConfig(path=temp_vault)
        )

        config2 = Config(
            notion=NotionConfig(token="secret_token2", parent_page_id="parent2"),
            vault=VaultConfig(path=temp_vault)
        )

        orch1 = MigrationOrchestrator(
            config=config1,
            state_manager=mock_components["state_manager"],
            vault_scanner=mock_components["vault_scanner"],
            markdown_parser=mock_components["markdown_parser"],
            notion_converter=mock_components["notion_converter"],
            image_uploader=mock_components["image_uploader"],
            notion_client=mock_components["notion_client"]
        )

        orch2 = MigrationOrchestrator(
            config=config2,
            state_manager=mock_components["state_manager"],
            vault_scanner=mock_components["vault_scanner"],
            markdown_parser=mock_components["markdown_parser"],
            notion_converter=mock_components["notion_converter"],
            image_uploader=mock_components["image_uploader"],
            notion_client=mock_components["notion_client"]
        )

        assert orch1.config.notion.token != orch2.config.notion.token
        assert orch1.config.notion.parent_page_id != orch2.config.notion.parent_page_id

    def test_migration_report_with_errors(self):
        """Test migration report with errors"""
        errors = [
            {"file": "/vault/note1.md", "error": "Parse error"},
            {"file": "/vault/note2.md", "error": "Upload failed"}
        ]

        report = MigrationReport(
            migration_id=1,
            started_at=datetime.now(),
            completed_at=datetime.now(),
            duration_seconds=120,
            phase=MigrationPhase.FAILED,
            total_files=10,
            successful_files=8,
            failed_files=2,
            skipped_files=0,
            total_images=0,
            uploaded_images=0,
            failed_images=0,
            total_links=0,
            resolved_links=0,
            broken_links=[],
            errors=errors,
            avg_file_time=12,
            api_calls=50
        )

        assert len(report.errors) == 2
        assert report.errors[0]["file"] == "/vault/note1.md"

    def test_migration_report_to_dict_formatting(self):
        """Test migration report dictionary formatting"""
        report = MigrationReport(
            migration_id=1,
            started_at=datetime(2026, 1, 1, 12, 0, 0),
            completed_at=datetime(2026, 1, 1, 13, 0, 0),
            duration_seconds=3600.5,
            phase=MigrationPhase.COMPLETED,
            total_files=10,
            successful_files=7,
            failed_files=3,
            skipped_files=0,
            total_images=5,
            uploaded_images=5,
            failed_images=0,
            total_links=20,
            resolved_links=20,
            broken_links=[],
            errors=[],
            avg_file_time=360.05,
            api_calls=50
        )

        report_dict = report.to_dict()

        # Check formatting
        assert report_dict["files"]["success_rate"] == "70.00%"
        assert report_dict["performance"]["avg_file_time"] == "360.05s"
        assert report_dict["duration_seconds"] == 3600.5

    def test_phase_upload_images(self, orchestrator, mock_components):
        """Test _phase_upload_images method"""
        # Setup parsed data with images
        parsed_data = {
            "file1.md": Mock(images=[
                Mock(file_name="img1.png", resolved_path="/path/to/img1.png"),
                Mock(file_name="img2.jpg", resolved_path="/path/to/img2.jpg")
            ])
        }

        # Mock image uploader
        mock_components["image_uploader"].upload_all.return_value = {
            "/path/to/img1.png": "upload-id-1",
            "/path/to/img2.jpg": "upload-id-2"
        }

        # Call phase
        upload_map = orchestrator._phase_upload_images(parsed_data)

        # Verify
        assert len(upload_map) == 2
        assert upload_map["/path/to/img1.png"] == "upload-id-1"
        mock_components["image_uploader"].upload_all.assert_called_once()

    def test_phase_create_pages(self, orchestrator, mock_components):
        """Test _phase_create_pages method"""
        # Setup files with proper attributes (not nested Mocks)
        file1 = Mock()
        file1.path = "/vault/note1.md"
        file1.name = "note1"
        file1.folder = "/"

        file2 = Mock()
        file2.path = "/vault/note2.md"
        file2.name = "note2"
        file2.folder = "/"

        files = [file1, file2]

        # Mock state manager to return None for parsed content (skip topological sort)
        mock_components["state_manager"].get_parsed_content.return_value = None

        # Mock notion client
        mock_components["notion_client"].create_page.side_effect = ["page-id-1", "page-id-2"]

        # Call phase
        page_id_map = orchestrator._phase_create_pages(files)

        # Verify (page_id_map uses file.name as key, not file.path)
        assert len(page_id_map) == 2
        assert page_id_map["note1"] == "page-id-1"
        assert page_id_map["note2"] == "page-id-2"

    def test_phase_create_pages_with_intermediate_folders(self, orchestrator, mock_components):
        """Test _phase_create_pages creates intermediate parent folders"""
        # Enable folder structure preservation
        orchestrator.config.migration.preserve_folder_structure = True

        # Setup files - only file in Areas/Life/Todo.md, no files directly in Areas/
        file1 = Mock()
        file1.path = "/vault/Areas/Life/Todo.md"
        file1.name = "Todo"
        file1.folder = "Areas/Life"

        files = [file1]

        # Mock state manager to return None for parsed content (skip topological sort)
        mock_components["state_manager"].get_parsed_content.return_value = None

        # Mock notion client - should create: Areas folder, Areas/Life folder, Todo page
        mock_components["notion_client"].create_page.side_effect = [
            "folder-areas-id",      # Areas folder
            "folder-life-id",       # Areas/Life folder
            "page-todo-id"          # Todo.md page
        ]

        # Call phase
        page_id_map = orchestrator._phase_create_pages(files)

        # Verify all 3 pages were created (2 folders + 1 file)
        assert mock_components["notion_client"].create_page.call_count == 3

        # Verify the file page was mapped (page_id_map uses file.name as key)
        assert page_id_map["Todo"] == "page-todo-id"

        # Verify folder hierarchy was created in correct order
        calls = mock_components["notion_client"].create_page.call_args_list

        # First call: Create Areas folder under root
        assert "📁 Areas" in str(calls[0])

        # Second call: Create Life folder under Areas
        assert "📁 Life" in str(calls[1])

        # Third call: Create Todo page under Life
        assert "Todo" in str(calls[2])
        assert "📁" not in str(calls[2])  # File page should not have folder emoji

    def test_phase_populate_content(self, orchestrator, mock_components):
        """Test _phase_populate_content method"""
        # Setup
        orchestrator.page_id_map = {"/vault/note1.md": "page-id-1"}
        orchestrator.upload_map = {"/path/img.png": "upload-id-1"}

        parsed_data = {
            "/vault/note1.md": Mock(
                raw_content="# Test",
                images=[Mock(file_name="img.png", resolved_path="/path/img.png")]
            )
        }

        # Mock converter
        mock_components["converter"].convert.return_value = [
            {"type": "heading_1", "heading_1": {"rich_text": [{"text": {"content": "Test"}}]}}
        ]

        # Call phase
        orchestrator._phase_populate_content(parsed_data)

        # Verify converter was called
        mock_components["converter"].convert.assert_called_once()
        # Verify blocks were appended
        mock_components["notion_client"].append_blocks.assert_called_once()

    def test_phase_verify(self, orchestrator, mock_components):
        """Test _phase_verify method"""
        # Setup
        orchestrator.page_id_map = {
            "/vault/note1.md": "page-id-1",
            "/vault/note2.md": "page-id-2"
        }

        # Mock notion client get_page
        mock_components["notion_client"].get_page.return_value = {"id": "page-id-1"}

        # Call phase
        verification = orchestrator._phase_verify()

        # Verify
        assert "verified_pages" in verification
        assert verification["verified_pages"] == 2

    def test_topological_sort_simple(self, orchestrator):
        """Test _topological_sort with simple dependency"""
        # Create files with wikilinks
        file1 = Mock(path="/vault/note1.md", name="note1")
        file2 = Mock(path="/vault/note2.md", name="note2")

        # note2 links to note1
        orchestrator.state.get_parsed_content.side_effect = [
            Mock(wikilinks=[]),  # note1 has no links
            Mock(wikilinks=[Mock(target="note1")])  # note2 links to note1
        ]

        files = [file2, file1]  # Unsorted order

        # Sort
        sorted_files = orchestrator._topological_sort(files)

        # note1 should come before note2
        assert sorted_files[0].name == "note1"
        assert sorted_files[1].name == "note2"

    def test_topological_sort_circular_dependency(self, orchestrator):
        """Test _topological_sort handles circular dependencies"""
        # Create files with circular links
        file1 = Mock(path="/vault/note1.md", name="note1")
        file2 = Mock(path="/vault/note2.md", name="note2")

        # note1 links to note2, note2 links to note1
        orchestrator.state.get_parsed_content.side_effect = [
            Mock(wikilinks=[Mock(target="note2")]),
            Mock(wikilinks=[Mock(target="note1")])
        ]

        files = [file1, file2]

        # Should handle circular dependency gracefully
        sorted_files = orchestrator._topological_sort(files)

        # Should return all files even with circular dependency
        assert len(sorted_files) == 2

    def test_resume_migration(self, orchestrator, mock_components):
        """Test resume_migration method"""
        # Mock incomplete migration
        mock_components["state_manager"].get_incomplete_migration.return_value = 1
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.PARSING
        mock_components["state_manager"].get_scanned_files.return_value = []

        # Mock to return completed phase
        mock_components["state_manager"].get_current_phase.return_value = MigrationPhase.COMPLETED

        # Call resume
        report = orchestrator.resume_migration()

        # Verify
        assert report is not None
        assert isinstance(report, MigrationReport)

    def test_rollback(self, orchestrator, mock_components):
        """Test rollback method"""
        # Setup
        migration_id = 1
        mock_components["state_manager"].get_created_pages.return_value = [
            ("page-id-1", "/vault/note1.md"),
            ("page-id-2", "/vault/note2.md")
        ]

        # Call rollback
        success = orchestrator.rollback(migration_id)

        # Verify pages were deleted
        assert mock_components["notion_client"].delete_page.call_count == 2
        # Verify migration was deleted from state
        mock_components["state_manager"].delete_migration.assert_called_once_with(migration_id)
        assert success is True

    def test_rollback_with_errors(self, orchestrator, mock_components):
        """Test rollback handles deletion errors"""
        # Setup
        migration_id = 1
        mock_components["state_manager"].get_created_pages.return_value = [
            ("page-id-1", "/vault/note1.md")
        ]

        # Mock delete to raise error
        mock_components["notion_client"].delete_page.side_effect = Exception("Delete failed")

        # Call rollback - should not raise
        success = orchestrator.rollback(migration_id)

        # Should still try to delete migration record
        mock_components["state_manager"].delete_migration.assert_called_once()
        assert success is True  # Returns True even with errors

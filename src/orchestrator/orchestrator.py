"""
Migration Orchestrator Module

This module provides the main orchestrator that coordinates all modules
to execute the complete migration process from Obsidian to Notion.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum
import time
from datetime import datetime
from pathlib import Path
import json
import os
import logging
from collections import defaultdict, deque

# Import configuration and other modules
from ..config.manager import Config
from ..state.manager import StateManager
from ..scanner.vault_scanner import VaultScanner, FileMetadata
from ..parser.markdown_parser import MarkdownParser, ParsedContent
from ..converter.notion_converter import NotionConverter
from ..image_uploader.uploader import ImageUploader
from ..notion_client.client import NotionClient

# Setup logger
logger = logging.getLogger(__name__)


class MigrationPhase(Enum):
    """Migration phases"""
    NOT_STARTED = "not_started"
    SCANNING = "scanning"
    PARSING = "parsing"
    UPLOADING_IMAGES = "uploading_images"
    CREATING_PAGES = "creating_pages"
    POPULATING_CONTENT = "populating_content"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class MigrationReport:
    """Migration report"""
    migration_id: int
    started_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: float
    phase: MigrationPhase

    # File statistics
    total_files: int
    successful_files: int
    failed_files: int
    skipped_files: int

    # Image statistics
    total_images: int
    uploaded_images: int
    failed_images: int

    # Link statistics
    total_links: int
    resolved_links: int
    broken_links: List[str]

    # Error list
    errors: List[Dict[str, str]]

    # Performance metrics
    avg_file_time: float
    api_calls: int

    def success_rate(self) -> float:
        """Success rate"""
        if self.total_files == 0:
            return 0.0
        return self.successful_files / self.total_files

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "migration_id": self.migration_id,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": self.duration_seconds,
            "phase": self.phase.value,
            "files": {
                "total": self.total_files,
                "successful": self.successful_files,
                "failed": self.failed_files,
                "skipped": self.skipped_files,
                "success_rate": f"{self.success_rate():.2%}"
            },
            "images": {
                "total": self.total_images,
                "uploaded": self.uploaded_images,
                "failed": self.failed_images
            },
            "links": {
                "total": self.total_links,
                "resolved": self.resolved_links,
                "broken": self.broken_links
            },
            "errors": self.errors,
            "performance": {
                "avg_file_time": f"{self.avg_file_time:.2f}s",
                "api_calls": self.api_calls
            }
        }


class MigrationOrchestrator:
    """Main orchestrator"""

    def __init__(
        self,
        config: Config,
        state_manager: StateManager,
        vault_scanner: VaultScanner,
        markdown_parser: MarkdownParser,
        notion_converter: NotionConverter,
        image_uploader: ImageUploader,
        notion_client: NotionClient
    ):
        """
        Initialize orchestrator

        Args:
            config: Configuration object
            state_manager: State manager
            vault_scanner: Vault scanner
            markdown_parser: Markdown parser
            notion_converter: Notion converter
            image_uploader: Image uploader
            notion_client: Notion client
        """
        self.config = config
        self.state = state_manager
        self.scanner = vault_scanner
        self.parser = markdown_parser
        self.converter = notion_converter
        self.uploader = image_uploader
        self.notion = notion_client

        # Runtime data
        self.migration_id: Optional[int] = None
        self.start_time: Optional[datetime] = None
        self.page_id_map: Dict[str, str] = {}  # {note_name: page_id}
        self.upload_map: Dict[str, str] = {}   # {image_path: upload_id}

    def run_migration(self, dry_run: bool = False) -> MigrationReport:
        """
        Execute complete migration

        Args:
            dry_run: Whether this is a dry run (no actual creation)

        Returns:
            MigrationReport
        """
        self.start_time = datetime.now()

        try:
            # Initialize migration record
            self.migration_id = self.state.create_migration(
                vault_path=self.config.vault.path,
                notion_parent_id=self.config.notion.parent_page_id
            )

            logger.info(f"Starting migration #{self.migration_id}")
            logger.info(f"Vault: {self.config.vault.path}")
            logger.info(f"Dry run: {dry_run}")

            # Phase 1: Scan
            logger.info("\n" + "="*60)
            logger.info("Phase 1: Scanning Vault")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.SCANNING)
            files = self._phase_scan()
            logger.info(f"Found {len(files)} markdown files")

            # Phase 2: Parse
            logger.info("\n" + "="*60)
            logger.info("Phase 2: Parsing Markdown")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.PARSING)
            parsed_data = self._phase_parse(files)
            logger.info(f"Parsed {len(parsed_data)} files")

            if dry_run:
                logger.info("\nDry run mode - stopping here")
                return self._generate_report()

            # Phase 3: Upload images
            logger.info("\n" + "="*60)
            logger.info("Phase 3: Uploading Images")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.UPLOADING_IMAGES)
            self.upload_map = self._phase_upload_images(parsed_data)
            logger.info(f"Uploaded {len(self.upload_map)} images")

            # Phase 4: Create pages
            logger.info("\n" + "="*60)
            logger.info("Phase 4: Creating Pages")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.CREATING_PAGES)
            self.page_id_map = self._phase_create_pages(files)
            logger.info(f"Created {len(self.page_id_map)} pages")

            # Phase 5: Populate content
            logger.info("\n" + "="*60)
            logger.info("Phase 5: Populating Content")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.POPULATING_CONTENT)
            self._phase_populate_content(parsed_data)
            logger.info(f"Populated content")

            # Phase 6: Verify
            logger.info("\n" + "="*60)
            logger.info("Phase 6: Verifying")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.VERIFYING)
            verification = self._phase_verify()
            logger.info(f"Verification complete")

            # Complete
            self.state.update_phase(self.migration_id, MigrationPhase.COMPLETED)
            logger.info("\n" + "="*60)
            logger.info("Migration Completed Successfully!")
            logger.info("="*60)

            return self._generate_report()

        except Exception as e:
            logger.critical(f"Migration failed: {e}", exc_info=True)
            if self.migration_id:
                self.state.update_phase(self.migration_id, MigrationPhase.FAILED)
            raise

        finally:
            # Cleanup resources
            self.state.checkpoint()

    def run_test_migration(self, files: List[FileMetadata], dry_run: bool = False) -> MigrationReport:
        """
        Execute test migration with specific files

        Args:
            files: List of files to migrate
            dry_run: Whether this is a dry run

        Returns:
            MigrationReport
        """
        self.start_time = datetime.now()

        try:
            # Initialize migration record
            self.migration_id = self.state.create_migration(
                vault_path=self.config.vault.path,
                notion_parent_id=self.config.notion.parent_page_id
            )

            logger.info(f"Starting test migration #{self.migration_id}")
            logger.info(f"Testing with {len(files)} files")
            logger.info(f"Dry run: {dry_run}")

            # Save file metadata
            for file in files:
                self.state.save_file_metadata(
                    migration_id=self.migration_id,
                    file_metadata=file
                )

            # Phase 2: Parse
            logger.info("\n" + "="*60)
            logger.info("Phase 2: Parsing Markdown")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.PARSING)
            parsed_data = self._phase_parse(files)
            logger.info(f"Parsed {len(parsed_data)} files")

            if dry_run:
                logger.info("\nDry run mode - stopping here")
                return self._generate_report()

            # Phase 3: Upload images
            logger.info("\n" + "="*60)
            logger.info("Phase 3: Uploading Images")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.UPLOADING_IMAGES)
            self.upload_map = self._phase_upload_images(parsed_data)
            logger.info(f"Uploaded {len(self.upload_map)} images")

            # Phase 4: Create pages
            logger.info("\n" + "="*60)
            logger.info("Phase 4: Creating Pages")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.CREATING_PAGES)
            self.page_id_map = self._phase_create_pages(files)
            logger.info(f"Created {len(self.page_id_map)} pages")

            # Phase 5: Populate content
            logger.info("\n" + "="*60)
            logger.info("Phase 5: Populating Content")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.POPULATING_CONTENT)
            self._phase_populate_content(parsed_data)
            logger.info(f"Populated content")

            # Phase 6: Verify
            logger.info("\n" + "="*60)
            logger.info("Phase 6: Verifying")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.VERIFYING)
            verification = self._phase_verify()
            logger.info(f"Verification complete")

            # Complete
            self.state.update_phase(self.migration_id, MigrationPhase.COMPLETED)
            logger.info("\n" + "="*60)
            logger.info("Test Migration Completed Successfully!")
            logger.info("="*60)

            return self._generate_report()

        except Exception as e:
            logger.critical(f"Test migration failed: {e}", exc_info=True)
            if self.migration_id:
                self.state.update_phase(self.migration_id, MigrationPhase.FAILED)
            raise

        finally:
            # Cleanup resources
            self.state.checkpoint()

    def resume_migration(self) -> MigrationReport:
        """
        Resume interrupted migration

        Returns:
            MigrationReport
        """
        # Find incomplete migration
        migration_id = self.state.get_incomplete_migration()

        if not migration_id:
            raise ValueError("No incomplete migration found")

        self.migration_id = migration_id
        self.start_time = self.state.get_migration_start_time(migration_id)

        logger.info(f"Resuming migration #{migration_id}")

        try:
            # Get current phase
            current_phase = self.state.get_current_phase(migration_id)
            logger.info(f"Current phase: {current_phase.value}")

            # Load completed data
            self.page_id_map = self.state.get_page_mappings(migration_id)
            self.upload_map = self.state.get_image_uploads(migration_id)
            logger.info(f"Loaded {len(self.page_id_map)} page mappings, {len(self.upload_map)} image uploads")

            # Get scanned files
            files = self.state.get_scanned_files(migration_id)
            logger.info(f"Loaded {len(files)} scanned files")

            # Continue from current phase
            if current_phase == MigrationPhase.SCANNING:
                logger.info("Resuming from SCANNING phase")
                return self.run_migration()

            elif current_phase == MigrationPhase.PARSING:
                logger.info("Resuming from PARSING phase")
                parsed_data = self._phase_parse(files)
                logger.info(f"Parsed {len(parsed_data)} files")

                # Continue to image upload
                logger.info("\n" + "="*60)
                logger.info("Phase 3: Uploading Images")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.UPLOADING_IMAGES)
                self.upload_map = self._phase_upload_images(parsed_data)
                logger.info(f"Uploaded {len(self.upload_map)} images")

                # Continue to create pages
                logger.info("\n" + "="*60)
                logger.info("Phase 4: Creating Pages")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.CREATING_PAGES)
                self.page_id_map = self._phase_create_pages(files)
                logger.info(f"Created {len(self.page_id_map)} pages")

                # Continue to populate content
                logger.info("\n" + "="*60)
                logger.info("Phase 5: Populating Content")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.POPULATING_CONTENT)
                self._phase_populate_content(parsed_data)
                logger.info(f"Populated content")

                # Verify
                logger.info("\n" + "="*60)
                logger.info("Phase 6: Verifying")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.VERIFYING)
                verification = self._phase_verify()
                logger.info(f"Verification complete")

            elif current_phase == MigrationPhase.UPLOADING_IMAGES:
                logger.info("Resuming from UPLOADING_IMAGES phase")
                # Re-parse files to get parsed data
                parsed_data = {}
                for file in files:
                    try:
                        with open(file.path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        parsed = self.parser.parse(content)
                        parsed_data[file.path] = parsed
                    except Exception as e:
                        logger.error(f"Failed to parse {file.path}: {e}")

                logger.info(f"Re-parsed {len(parsed_data)} files")

                # Continue image upload (will skip already uploaded)
                logger.info("\n" + "="*60)
                logger.info("Phase 3: Uploading Images (continuing)")
                logger.info("="*60)
                self.upload_map = self._phase_upload_images(parsed_data)
                logger.info(f"Uploaded {len(self.upload_map)} images")

                # Continue to create pages
                logger.info("\n" + "="*60)
                logger.info("Phase 4: Creating Pages")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.CREATING_PAGES)
                self.page_id_map = self._phase_create_pages(files)
                logger.info(f"Created {len(self.page_id_map)} pages")

                # Continue to populate content
                logger.info("\n" + "="*60)
                logger.info("Phase 5: Populating Content")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.POPULATING_CONTENT)
                self._phase_populate_content(parsed_data)
                logger.info(f"Populated content")

                # Verify
                logger.info("\n" + "="*60)
                logger.info("Phase 6: Verifying")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.VERIFYING)
                verification = self._phase_verify()
                logger.info(f"Verification complete")

            elif current_phase == MigrationPhase.CREATING_PAGES:
                logger.info("Resuming from CREATING_PAGES phase")
                # Re-parse files
                parsed_data = {}
                for file in files:
                    try:
                        with open(file.path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        parsed = self.parser.parse(content)
                        parsed_data[file.path] = parsed
                    except Exception as e:
                        logger.error(f"Failed to parse {file.path}: {e}")

                # Continue to create pages
                logger.info("\n" + "="*60)
                logger.info("Phase 4: Creating Pages (continuing)")
                logger.info("="*60)
                self.page_id_map = self._phase_create_pages(files)
                logger.info(f"Created {len(self.page_id_map)} pages")

                # Continue to populate content
                logger.info("\n" + "="*60)
                logger.info("Phase 5: Populating Content")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.POPULATING_CONTENT)
                self._phase_populate_content(parsed_data)
                logger.info(f"Populated content")

                # Verify
                logger.info("\n" + "="*60)
                logger.info("Phase 6: Verifying")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.VERIFYING)
                verification = self._phase_verify()
                logger.info(f"Verification complete")

            elif current_phase == MigrationPhase.POPULATING_CONTENT:
                logger.info("Resuming from POPULATING_CONTENT phase")
                # Re-parse files
                parsed_data = {}
                for file in files:
                    try:
                        with open(file.path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        parsed = self.parser.parse(content)
                        parsed_data[file.path] = parsed
                    except Exception as e:
                        logger.error(f"Failed to parse {file.path}: {e}")

                # Continue to populate content
                logger.info("\n" + "="*60)
                logger.info("Phase 5: Populating Content (continuing)")
                logger.info("="*60)
                self._phase_populate_content(parsed_data)
                logger.info(f"Populated content")

                # Verify
                logger.info("\n" + "="*60)
                logger.info("Phase 6: Verifying")
                logger.info("="*60)
                self.state.update_phase(self.migration_id, MigrationPhase.VERIFYING)
                verification = self._phase_verify()
                logger.info(f"Verification complete")

            # Complete
            self.state.update_phase(self.migration_id, MigrationPhase.COMPLETED)
            logger.info("\n" + "="*60)
            logger.info("Migration Resumed and Completed Successfully!")
            logger.info("="*60)

            return self._generate_report()

        except Exception as e:
            logger.critical(f"Resume failed: {e}", exc_info=True)
            if self.migration_id:
                self.state.update_phase(self.migration_id, MigrationPhase.FAILED)
            raise

        finally:
            # Cleanup resources
            self.state.checkpoint()

    def rollback(self, migration_id: int, keep_images: bool = True) -> bool:
        """
        Rollback migration

        Args:
            migration_id: Migration ID
            keep_images: Whether to keep uploaded images (default: True)

        Returns:
            Whether successful
        """
        logger.warning(f"Rolling back migration #{migration_id}")

        # Get all created pages
        page_ids = self.state.get_created_pages(migration_id)
        logger.info(f"Found {len(page_ids)} pages to delete")

        success_count = 0
        fail_count = 0

        for page_id in page_ids:
            try:
                self.notion.delete_page(page_id)
                success_count += 1
                logger.info(f"Deleted page {page_id}")
            except Exception as e:
                logger.error(f"Failed to delete page {page_id}: {e}")
                fail_count += 1

        logger.info(f"Rollback complete: {success_count} deleted, {fail_count} failed")

        # Cleanup database records (but keep images if requested)
        self.state.delete_migration(migration_id, keep_images=keep_images)

        if keep_images:
            logger.info("Image uploads preserved for reuse")
        else:
            logger.info("Image upload records deleted")

        return fail_count == 0

    # Phase methods
    def _phase_scan(self) -> List[FileMetadata]:
        """Phase 1: Scan Vault"""
        files = self.scanner.scan(self.config.vault.path)

        # Save to state database
        for file in files:
            self.state.save_file_metadata(
                migration_id=self.migration_id,
                file_metadata=file
            )

        return files

    def _phase_parse(self, files: List[FileMetadata]) -> Dict[str, ParsedContent]:
        """
        Phase 2: Parse Markdown

        Args:
            files: File metadata list

        Returns:
            {file_path: ParsedContent}
        """
        from tqdm import tqdm

        parsed_data = {}

        for file in tqdm(files, desc="Parsing files"):
            try:
                with open(file.path, 'r', encoding='utf-8') as f:
                    content = f.read()

                parsed = self.parser.parse(content)

                # Resolve image paths
                note_dir = os.path.dirname(file.path)
                for img_ref in parsed.images:
                    img_ref.resolved_path = self.uploader.resolve_image_path(
                        img_ref.file_name,
                        note_dir
                    )

                parsed_data[file.path] = parsed

                # Save parsed result
                self.state.save_parsed_content(
                    file_path=file.path,
                    parsed=parsed
                )

            except Exception as e:
                logger.error(f"Failed to parse {file.path}: {e}")
                self.state.mark_file_failed(file.path, str(e))

        return parsed_data

    def _phase_upload_images(
        self,
        parsed_data: Dict[str, ParsedContent]
    ) -> Dict[str, str]:
        """
        Phase 3: Upload images

        Args:
            parsed_data: Parsed content

        Returns:
            {image_path: upload_id}
        """
        # Collect all image references
        all_images = []
        for parsed in parsed_data.values():
            all_images.extend(parsed.images)

        # Check which images are already uploaded
        upload_map = {}
        images_to_upload = []

        for img_ref in all_images:
            if img_ref.resolved_path:
                # Check if image already uploaded in database
                existing_upload_id = self.state.get_image_upload(img_ref.resolved_path)
                if existing_upload_id:
                    upload_map[img_ref.resolved_path] = existing_upload_id
                    logger.info(f"Reusing existing upload for: {img_ref.file_name}")
                else:
                    images_to_upload.append(img_ref)

        # Batch upload only new images
        if images_to_upload:
            logger.info(f"Uploading {len(images_to_upload)} new images (skipped {len(upload_map)} already uploaded)")
            new_uploads = self.uploader.upload_all(
                images_to_upload,
                max_workers=self.config.rate_limit.max_concurrent_requests
            )

            # Save upload records and merge with existing
            for img_path, upload_id in new_uploads.items():
                self.state.save_image_upload(img_path, upload_id)
                upload_map[img_path] = upload_id
        else:
            logger.info(f"All {len(upload_map)} images already uploaded, skipping upload phase")

        return upload_map

    def _phase_create_pages(self, files: List[FileMetadata]) -> Dict[str, str]:
        """
        Phase 4: Create pages

        Args:
            files: File metadata list

        Returns:
            {note_name: page_id}
        """
        from tqdm import tqdm
        import time

        page_id_map = {}
        folder_page_map = {}  # {folder_path: page_id}

        # Sort by dependency order (referenced notes created first)
        sorted_files = self._topological_sort(files)

        # Group files by folder
        files_by_folder = {}
        all_folders = set()  # Track all folders including intermediate ones

        for file in sorted_files:
            folder = file.folder if file.folder != "/" else ""
            if folder not in files_by_folder:
                files_by_folder[folder] = []
            files_by_folder[folder].append(file)

            # Add all parent folders to ensure they're created
            if folder and self.config.migration.preserve_folder_structure:
                parts = folder.split('/')
                for i in range(len(parts)):
                    parent_path = '/'.join(parts[:i+1])
                    all_folders.add(parent_path)

        # Sort folders by depth (create parent folders first)
        sorted_folders = sorted(all_folders, key=lambda f: f.count('/'))

        logger.info(f"Creating folder structure: {len(sorted_folders)} folders")

        # Create all folder pages first
        if self.config.migration.preserve_folder_structure:
            for folder in tqdm(sorted_folders, desc="Creating folders"):
                if folder and folder not in folder_page_map:
                    try:
                        # Determine parent of this folder
                        parent_folder = '/'.join(folder.split('/')[:-1])
                        if parent_folder == "":
                            folder_parent_id = self.config.notion.parent_page_id
                        else:
                            folder_parent_id = folder_page_map.get(parent_folder, self.config.notion.parent_page_id)

                        # Check if folder already exists in Notion
                        folder_name = folder.split('/')[-1]
                        folder_title = f"📁 {folder_name}"

                        existing_folder_id = self.notion.query_child_pages(folder_parent_id, folder_title)

                        if existing_folder_id:
                            # Folder already exists, reuse it
                            folder_page_map[folder] = existing_folder_id
                            logger.info(f"Reusing existing folder page: {folder}")
                        else:
                            # Create new folder page
                            folder_page_id = self.notion.create_page(
                                title=folder_title,
                                parent_id=folder_parent_id
                            )
                            folder_page_map[folder] = folder_page_id
                            logger.info(f"Created folder page: {folder}")

                        time.sleep(self.config.rate_limit.request_delay)

                    except Exception as e:
                        logger.error(f"Failed to create folder page {folder}: {e}")

        # Now create file pages
        logger.info(f"Creating {len(sorted_files)} file pages")

        for file in tqdm(sorted_files, desc="Creating pages"):
            try:
                # Determine parent for this file
                folder = file.folder if file.folder != "/" else ""

                if folder and self.config.migration.preserve_folder_structure:
                    folder_parent_id = folder_page_map.get(folder, self.config.notion.parent_page_id)
                else:
                    folder_parent_id = self.config.notion.parent_page_id

                # Check if file page already exists in Notion
                existing_page_id = self.notion.query_child_pages(folder_parent_id, file.name)

                if existing_page_id:
                    # Page already exists, reuse it
                    page_id_map[file.name] = existing_page_id
                    logger.info(f"Reusing existing file page: {file.name}")

                    # Update mapping in state
                    self.state.save_page_mapping(file.path, existing_page_id)
                else:
                    # Create new page under appropriate parent
                    page_id = self.notion.create_page(
                        title=file.name,
                        parent_id=folder_parent_id
                    )

                    page_id_map[file.name] = page_id

                    # Save mapping
                    self.state.save_page_mapping(file.path, page_id)
                    self.state.mark_file_completed(file.path, page_id)

                    logger.info(f"Created file page: {file.name}")

                # Rate limiting
                time.sleep(self.config.rate_limit.request_delay)

            except Exception as e:
                logger.error(f"Failed to create page for {file.name}: {e}")
                self.state.mark_file_failed(file.path, str(e))

        logger.info(f"Created {len(folder_page_map)} folder pages and {len(page_id_map)} file pages")
        return page_id_map

    def _phase_populate_content(
        self,
        parsed_data: Dict[str, ParsedContent]
    ) -> None:
        """
        Phase 5: Populate content

        Args:
            parsed_data: Parsed content
        """
        from tqdm import tqdm
        import time

        for file_path, parsed in tqdm(parsed_data.items(), desc="Populating content"):
            try:
                # Get page ID
                file_name = os.path.basename(file_path).replace('.md', '')
                page_id = self.page_id_map.get(file_name)

                if not page_id:
                    logger.warning(f"Page ID not found for {file_name}, skipping")
                    continue

                # Convert to Notion blocks
                blocks = self.converter.convert(
                    parsed=parsed,
                    page_id_map=self.page_id_map,
                    upload_map=self.upload_map
                )

                # Debug: log blocks for troubleshooting
                if logger.isEnabledFor(logging.DEBUG):
                    import json
                    logger.debug(f"Generated blocks for {file_name}:")
                    logger.debug(json.dumps(blocks, indent=2, ensure_ascii=False))

                # Add in batches (100 blocks/request)
                for i in range(0, len(blocks), 100):
                    batch = blocks[i:i+100]
                    self.notion.append_blocks(page_id, batch)
                    time.sleep(self.config.rate_limit.request_delay)

                # Mark file as completed after successful population
                self.state.mark_file_completed(file_path, page_id)

            except Exception as e:
                logger.error(f"Failed to populate {file_path}: {e}")
                self.state.mark_file_failed(file_path, str(e))

    def _phase_verify(self) -> Dict[str, any]:
        """
        Phase 6: Verify results

        Returns:
            Verification results
        """
        verification = {
            "pages_created": len(self.page_id_map),
            "images_uploaded": len(self.upload_map),
            "broken_links": [],
            "missing_images": []
        }

        # Verify links
        for note_name, page_id in self.page_id_map.items():
            try:
                # Check if page exists
                page = self.notion.get_page(page_id)
                if not page:
                    verification["broken_links"].append(note_name)
            except Exception as e:
                logger.warning(f"Failed to verify page {note_name}: {e}")

        return verification

    # Helper methods
    def _topological_sort(self, files: List[FileMetadata]) -> List[FileMetadata]:
        """
        Topological sort: referenced files created first

        Args:
            files: File list

        Returns:
            Sorted file list
        """
        from collections import defaultdict, deque

        # Quick check: if get_parsed_content is not implemented, skip sorting
        # This avoids the expensive operation of checking all files
        if len(files) > 0:
            test_parsed = self.state.get_parsed_content(files[0].path)
            if test_parsed is None:
                logger.info("Parsed content not available in state, skipping topological sort")
                return files

        # Build dependency graph
        graph = defaultdict(list)
        in_degree = defaultdict(int)
        file_map = {f.name: f for f in files}

        for file in files:
            parsed = self.state.get_parsed_content(file.path)
            if parsed:
                for link in parsed.wikilinks:
                    target = link.target
                    if target in file_map:
                        graph[target].append(file.name)
                        in_degree[file.name] += 1

        # Topological sort (Kahn's algorithm)
        queue = deque([f.name for f in files if in_degree[f.name] == 0])
        sorted_names = []

        while queue:
            node = queue.popleft()
            sorted_names.append(node)

            for neighbor in graph[node]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        # Convert back to file objects
        sorted_files = [file_map[name] for name in sorted_names if name in file_map]

        # Handle circular dependencies (remaining files)
        remaining = [f for f in files if f.name not in sorted_names]
        sorted_files.extend(remaining)

        # Secondary sort by filename (natural sort) while preserving dependency order
        # Group files by their dependency level, then sort within each level
        try:
            from natsort import natsorted
            # Use natural sort for better handling of numbers in filenames
            sorted_files = natsorted(sorted_files, key=lambda f: f.name)
            logger.info("Applied natural sort by filename")
        except ImportError:
            # Fallback to regular sort if natsort is not available
            sorted_files.sort(key=lambda f: f.name)
            logger.info("Applied regular sort by filename (natsort not available)")

        return sorted_files

    def retry_failed_files(self, specific_files: Optional[List[str]] = None) -> MigrationReport:
        """
        Retry migration for failed files from the last migration

        This method:
        1. Finds all failed files from the last migration
        2. Clears existing page content (if page was created)
        3. Re-uploads expired images with fresh upload IDs
        4. Re-populates page content with new image references

        Args:
            specific_files: Optional list of specific file names to retry (e.g., ["2021年2月.md"])
                          If None, retries all failed/pending files

        Returns:
            MigrationReport
        """
        self.start_time = datetime.now()

        try:
            # Get the migration ID to retry from
            if specific_files:
                # For specific files, find the most recent migration that has ANY of these files
                # Search across all statuses (completed, pending, failed)
                stems = [Path(name).stem for name in specific_files]
                placeholders = ' OR '.join([f"file_path LIKE '%' || ? || '.md'" for _ in stems])
                last_migration_id = self.state.conn.execute(f"""
                    SELECT DISTINCT migration_id FROM files
                    WHERE {placeholders}
                    ORDER BY migration_id DESC
                    LIMIT 1
                """, tuple(stems)).fetchone()
                last_migration_id = last_migration_id[0] if last_migration_id else None
            else:
                # For general retry, find migrations with failed/pending files
                last_migration_id = self.state.get_last_migration_id()

            if not last_migration_id:
                raise ValueError("No previous migration found")

            logger.info(f"Retrying failed files from migration #{last_migration_id}")

            # Create a new migration record for the retry
            self.migration_id = self.state.create_migration(
                vault_path=self.config.vault.path,
                notion_parent_id=self.config.notion.parent_page_id
            )

            logger.info(f"Created retry migration #{self.migration_id}")

            # Get files to retry
            if specific_files:
                # Get specific files by name (regardless of status)
                failed_files_data = self.state.get_files_by_names(last_migration_id, specific_files)
                if failed_files_data:
                    logger.info(f"Found {len(failed_files_data)} files matching: {', '.join(specific_files)}")
                else:
                    logger.warning(f"No files found matching: {', '.join(specific_files)}")
            else:
                # Get all failed/pending files
                failed_files_data = self.state.get_failed_files(last_migration_id)

            if not failed_files_data:
                logger.info("No files to retry")
                return self._generate_report()

            logger.info(f"Processing {len(failed_files_data)} files for retry")

            # Convert to FileMetadata objects
            files = []
            for file_data in failed_files_data:
                file_path = Path(file_data['file_path'])
                if not file_path.exists():
                    logger.warning(f"File no longer exists: {file_path}")
                    continue

                stat = file_path.stat()
                files.append(FileMetadata(
                    path=str(file_path),
                    name=file_path.stem,
                    size=stat.st_size,
                    modified_at=datetime.fromtimestamp(stat.st_mtime),
                    folder=str(file_path.parent.relative_to(self.config.vault.path)),
                    hash=file_data['file_hash'],
                    extension=file_path.suffix
                ))

            logger.info(f"Processing {len(files)} files")

            # Register files in the new migration and preserve their page IDs
            file_to_page_id = {}  # Map file path to page ID
            for i, file in enumerate(files):
                self.state.save_file_metadata(
                    migration_id=self.migration_id,
                    file_metadata=file
                )
                # Preserve the notion_page_id from the original migration
                original_page_id = failed_files_data[i].get('notion_page_id')
                if original_page_id:
                    file_to_page_id[file.path] = original_page_id
                    # Update the notion_page_id in the new migration record
                    self.state.conn.execute("""
                        UPDATE files
                        SET notion_page_id = ?
                        WHERE migration_id = ? AND file_path = ?
                    """, (original_page_id, self.migration_id, file.path))
                    self.state.conn.commit()

            # Phase 1: Parse files
            logger.info("\n" + "="*60)
            logger.info("Phase 1: Parsing Markdown")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.PARSING)
            parsed_data = self._phase_parse(files)
            logger.info(f"Parsed {len(parsed_data)} files")

            # Phase 2: Re-upload images (clear old expired uploads)
            logger.info("\n" + "="*60)
            logger.info("Phase 2: Re-uploading Images")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.UPLOADING_IMAGES)

            # Clear old image uploads for these files
            for file in files:
                self.state.clear_image_uploads_for_file(file.path)

            self.upload_map = self._phase_upload_images(parsed_data)
            logger.info(f"Uploaded {len(self.upload_map)} images")

            # Phase 3: Clear and re-populate content
            logger.info("\n" + "="*60)
            logger.info("Phase 3: Clearing and Re-populating Content")
            logger.info("="*60)
            self.state.update_phase(self.migration_id, MigrationPhase.POPULATING_CONTENT)

            # Get existing page IDs from ANY previous migration (not just the current one)
            for file_data in failed_files_data:
                file_path = file_data['file_path']
                file_name = Path(file_path).stem

                # Try to get page ID from the database (searches all migrations)
                page_id = self.state.get_page_id_by_file_path(file_path)

                if page_id:
                    # Clear existing content
                    logger.info(f"Clearing content for: {Path(file_path).name}")
                    self.notion.clear_page_content(page_id)

                    # Add to page_id_map for content population
                    self.page_id_map[file_name] = page_id
                else:
                    logger.warning(f"Page ID not found for: {Path(file_path).name} - skipping")

            # Re-populate content
            self._phase_populate_content(parsed_data)
            logger.info("Content re-populated")

            # Complete
            self.state.update_phase(self.migration_id, MigrationPhase.COMPLETED)
            logger.info("\n" + "="*60)
            logger.info("Retry Completed Successfully!")
            logger.info("="*60)

            return self._generate_report()

        except Exception as e:
            logger.critical(f"Retry failed: {e}", exc_info=True)
            if self.migration_id:
                self.state.update_phase(self.migration_id, MigrationPhase.FAILED)
            raise

        finally:
            # Cleanup resources
            self.state.checkpoint()

    def _generate_report(self) -> MigrationReport:
        """
        Generate migration report

        Returns:
            MigrationReport
        """
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()

        # Get statistics from state database
        stats = self.state.get_migration_stats(self.migration_id)

        report = MigrationReport(
            migration_id=self.migration_id,
            started_at=self.start_time,
            completed_at=end_time,
            duration_seconds=duration,
            phase=self.state.get_current_phase(self.migration_id),
            total_files=stats['total_files'],
            successful_files=stats['successful_files'],
            failed_files=stats['failed_files'],
            skipped_files=stats['skipped_files'],
            total_images=stats['total_images'],
            uploaded_images=stats['uploaded_images'],
            failed_images=stats['failed_images'],
            total_links=stats['total_links'],
            resolved_links=stats['resolved_links'],
            broken_links=stats['broken_links'],
            errors=stats['errors'],
            avg_file_time=duration / stats['total_files'] if stats['total_files'] > 0 else 0,
            api_calls=stats['api_calls']
        )

        # Save report
        self._save_report(report)

        return report

    def _save_report(self, report: MigrationReport) -> None:
        """Save report to file"""
        import json

        report_path = Path(self.config.reporting.report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)

        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)

        logger.info(f"Report saved to: {report_path}")

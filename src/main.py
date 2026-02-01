#!/usr/bin/env python3
"""
Main Entry Point for Obsidian to Notion Migration Tool

This script provides a command-line interface for migrating Obsidian vaults to Notion.
It supports various operations including full migration, dry-run mode, resume, and rollback.
"""

import argparse
import sys
import logging
from pathlib import Path
from typing import Optional
import json

# Import configuration and orchestrator
from .config.manager import ConfigManager, Config
from .state.manager import StateManager
from .scanner.vault_scanner import VaultScanner
from .parser.markdown_parser import MarkdownParser
from .converter.notion_converter import NotionConverter
from .image_uploader.uploader import ImageUploader
from .notion_client.client import NotionClient
from .orchestrator.orchestrator import MigrationOrchestrator, MigrationReport


def setup_logging(config: Config) -> None:
    """
    Setup logging configuration

    Args:
        config: Configuration object with logging settings
    """
    # Create logs directory if it doesn't exist
    log_file = Path(config.logging.file)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Configure logging format
    log_format = config.logging.format
    log_level = getattr(logging, config.logging.level.upper())

    # Setup handlers
    handlers = []

    if config.logging.console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(console_handler)

    if config.logging.file_output:
        file_handler = logging.FileHandler(config.logging.file, encoding='utf-8')
        file_handler.setLevel(log_level)
        file_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(file_handler)

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=handlers
    )

    # Set level for third-party loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)


def initialize_modules(config: Config) -> MigrationOrchestrator:
    """
    Initialize all modules and create orchestrator

    Args:
        config: Configuration object

    Returns:
        Initialized MigrationOrchestrator
    """
    logger = logging.getLogger(__name__)
    logger.info("Initializing modules...")

    # Initialize state manager
    state_manager = StateManager(config.state.database_path)
    logger.debug(f"State manager initialized with database: {config.state.database_path}")

    # Initialize vault scanner
    vault_scanner = VaultScanner()
    logger.debug("Vault scanner initialized")

    # Initialize markdown parser
    markdown_parser = MarkdownParser()
    logger.debug("Markdown parser initialized")

    # Initialize Notion client
    notion_client = NotionClient(
        token=config.notion.token
    )
    logger.debug("Notion client initialized")

    # Initialize image uploader
    image_uploader = ImageUploader(
        notion_client=notion_client,
        vault_root=config.vault.path,
        max_size_mb=config.images.max_size_mb,
        quality=config.images.quality
    )
    logger.debug("Image uploader initialized")

    # Initialize Notion converter
    notion_converter = NotionConverter()
    logger.debug("Notion converter initialized")

    # Create orchestrator
    orchestrator = MigrationOrchestrator(
        config=config,
        state_manager=state_manager,
        vault_scanner=vault_scanner,
        markdown_parser=markdown_parser,
        notion_converter=notion_converter,
        image_uploader=image_uploader,
        notion_client=notion_client
    )
    logger.info("All modules initialized successfully")

    return orchestrator


def print_report(report: MigrationReport) -> None:
    """
    Print migration report to console

    Args:
        report: Migration report object
    """
    print("\n" + "=" * 70)
    print("MIGRATION REPORT")
    print("=" * 70)
    print(f"\nMigration ID: {report.migration_id}")
    print(f"Status: {report.phase.value.upper()}")
    print(f"Duration: {report.duration_seconds:.2f} seconds")

    print(f"\nFiles:")
    print(f"  Total: {report.total_files}")
    print(f"  Successful: {report.successful_files}")
    print(f"  Failed: {report.failed_files}")
    print(f"  Skipped: {report.skipped_files}")
    print(f"  Success Rate: {report.success_rate():.2%}")

    print(f"\nImages:")
    print(f"  Total: {report.total_images}")
    print(f"  Uploaded: {report.uploaded_images}")
    print(f"  Failed: {report.failed_images}")

    print(f"\nLinks:")
    print(f"  Total: {report.total_links}")
    print(f"  Resolved: {report.resolved_links}")
    print(f"  Broken: {len(report.broken_links)}")

    if report.broken_links:
        print(f"\nBroken Links:")
        for link in report.broken_links[:10]:  # Show first 10
            print(f"  - {link}")
        if len(report.broken_links) > 10:
            print(f"  ... and {len(report.broken_links) - 10} more")

    print(f"\nPerformance:")
    print(f"  Average time per file: {report.avg_file_time:.2f}s")
    print(f"  Total API calls: {report.api_calls}")

    if report.errors:
        print(f"\nErrors ({len(report.errors)}):")
        for error in report.errors[:5]:  # Show first 5
            print(f"  - {error.get('file', 'Unknown')}: {error.get('error', 'Unknown error')}")
        if len(report.errors) > 5:
            print(f"  ... and {len(report.errors) - 5} more errors")

    print("\n" + "=" * 70)


def cmd_migrate(args: argparse.Namespace) -> int:
    """
    Execute migration command

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        logger.info(f"Loading configuration from: {args.config}")
        config = ConfigManager.load(args.config)

        # Override config with command-line arguments
        if args.dry_run:
            config.migration.dry_run = True
            logger.info("Dry-run mode enabled")

        if args.vault_path:
            config.vault.path = args.vault_path
            logger.info(f"Vault path overridden: {args.vault_path}")

        # Setup logging
        setup_logging(config)

        # Initialize modules
        orchestrator = initialize_modules(config)

        # Execute migration
        logger.info("\n" + "=" * 70)
        logger.info("STARTING MIGRATION")
        logger.info("=" * 70)
        logger.info(f"Vault: {config.vault.path}")
        logger.info(f"Notion Parent Page: {config.notion.parent_page_id}")
        logger.info(f"Dry Run: {config.migration.dry_run}")

        report = orchestrator.run_migration(dry_run=config.migration.dry_run)

        # Print report
        print_report(report)

        # Save report to file
        report_path = Path(config.reporting.report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)
        logger.info(f"\nReport saved to: {report_path}")

        # Return success if no failures
        if report.failed_files == 0:
            logger.info("\nMigration completed successfully!")
            return 0
        else:
            logger.warning(f"\nMigration completed with {report.failed_files} failures")
            return 1

    except FileNotFoundError as e:
        logger.error(f"Configuration file not found: {e}")
        return 1
    except ValueError as e:
        logger.error(f"Configuration validation failed: {e}")
        return 1
    except Exception as e:
        logger.critical(f"Migration failed with error: {e}", exc_info=True)
        return 1


def cmd_test(args: argparse.Namespace) -> int:
    """
    Test migration with specific files or folders

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        logger.info(f"Loading configuration from: {args.config}")
        config = ConfigManager.load(args.config)

        # Override config for test mode
        if args.dry_run:
            config.migration.dry_run = True
            logger.info("Dry-run mode enabled")

        # Setup logging
        setup_logging(config)

        # Initialize modules
        orchestrator = initialize_modules(config)

        # Validate test path
        vault_path = Path(config.vault.path)
        test_path = vault_path / args.path

        if not test_path.exists():
            logger.error(f"Test path does not exist: {test_path}")
            return 1

        # Execute test migration
        logger.info("\n" + "=" * 70)
        logger.info("STARTING TEST MIGRATION")
        logger.info("=" * 70)
        logger.info(f"Vault: {config.vault.path}")
        logger.info(f"Test Path: {args.path}")
        logger.info(f"Notion Parent Page: {config.notion.parent_page_id}")
        logger.info(f"Dry Run: {config.migration.dry_run}")

        # Scan only the specified path
        from .scanner.vault_scanner import FileMetadata
        import os
        import hashlib
        from datetime import datetime

        files = []
        if test_path.is_file():
            # Single file
            if test_path.suffix == '.md':
                stat = test_path.stat()
                rel_path = os.path.relpath(test_path, vault_path)
                folder = os.path.dirname(rel_path)
                if folder == "":
                    folder = "/"

                # Calculate hash
                hasher = hashlib.md5()
                with open(test_path, 'rb') as f:
                    for chunk in iter(lambda: f.read(4096), b""):
                        hasher.update(chunk)

                file_metadata = FileMetadata(
                    path=str(test_path.resolve()),
                    name=test_path.stem,
                    size=stat.st_size,
                    modified_at=datetime.fromtimestamp(stat.st_mtime),
                    folder=folder,
                    hash=hasher.hexdigest(),
                    extension=test_path.suffix
                )
                files.append(file_metadata)
                logger.info(f"Testing with 1 file: {test_path.name}")
        else:
            # Directory - scan all markdown files in it
            for root, dirs, filenames in os.walk(test_path):
                # Filter hidden directories
                dirs[:] = [d for d in dirs if not d.startswith('.')]

                for filename in filenames:
                    if filename.endswith('.md'):
                        file_path = os.path.join(root, filename)
                        stat = os.stat(file_path)
                        rel_path = os.path.relpath(file_path, vault_path)
                        folder = os.path.dirname(rel_path)
                        if folder == "":
                            folder = "/"

                        # Calculate hash
                        hasher = hashlib.md5()
                        with open(file_path, 'rb') as f:
                            for chunk in iter(lambda: f.read(4096), b""):
                                hasher.update(chunk)

                        file_metadata = FileMetadata(
                            path=file_path,
                            name=Path(filename).stem,
                            size=stat.st_size,
                            modified_at=datetime.fromtimestamp(stat.st_mtime),
                            folder=folder,
                            hash=hasher.hexdigest(),
                            extension=Path(filename).suffix
                        )
                        files.append(file_metadata)

            logger.info(f"Testing with {len(files)} files from folder: {args.path}")

        if not files:
            logger.error("No markdown files found in test path")
            return 1

        # Run test migration with filtered files
        report = orchestrator.run_test_migration(files, dry_run=config.migration.dry_run)

        # Print report
        print_report(report)

        # Save report to file
        report_path = Path("test_migration_report.json")
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)

        logger.info(f"\nReport saved to: {report_path}")
        logger.info("\nTest migration completed successfully!")

        return 0

    except Exception as e:
        logger.critical(f"Test migration failed with error: {e}", exc_info=True)
        return 1


def cmd_resume(args: argparse.Namespace) -> int:
    """
    Resume interrupted migration

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        logger.info(f"Loading configuration from: {args.config}")
        config = ConfigManager.load(args.config)

        # Setup logging
        setup_logging(config)

        # Initialize modules
        orchestrator = initialize_modules(config)

        # Resume migration
        logger.info("\n" + "=" * 70)
        logger.info("RESUMING MIGRATION")
        logger.info("=" * 70)

        report = orchestrator.resume_migration()

        # Print report
        print_report(report)

        # Save report to file
        report_path = Path(config.reporting.report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)
        logger.info(f"\nReport saved to: {report_path}")

        return 0 if report.failed_files == 0 else 1

    except ValueError as e:
        logger.error(f"Resume failed: {e}")
        return 1
    except Exception as e:
        logger.critical(f"Resume failed with error: {e}", exc_info=True)
        return 1


def cmd_rollback(args: argparse.Namespace) -> int:
    """
    Rollback a migration

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        logger.info(f"Loading configuration from: {args.config}")
        config = ConfigManager.load(args.config)

        # Setup logging
        setup_logging(config)

        # Initialize modules
        orchestrator = initialize_modules(config)

        # Confirm rollback
        if not args.force:
            print(f"\nWARNING: This will delete all pages created in migration #{args.migration_id}")
            response = input("Are you sure you want to continue? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Rollback cancelled by user")
                return 0

        # Execute rollback
        logger.info("\n" + "=" * 70)
        logger.info(f"ROLLING BACK MIGRATION #{args.migration_id}")
        logger.info("=" * 70)

        success = orchestrator.rollback(args.migration_id)

        if success:
            logger.info(f"\nRollback of migration #{args.migration_id} completed successfully")
            return 0
        else:
            logger.error(f"\nRollback of migration #{args.migration_id} completed with errors")
            return 1

    except Exception as e:
        logger.critical(f"Rollback failed with error: {e}", exc_info=True)
        return 1


def cmd_status(args: argparse.Namespace) -> int:
    """
    Show migration status

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        config = ConfigManager.load(args.config)

        # Initialize state manager
        state_manager = StateManager(config.state.database_path)

        # Get incomplete migration
        migration_id = state_manager.get_incomplete_migration()

        if not migration_id:
            print("\nNo incomplete migration found")
            return 0

        # Get migration info
        print(f"\nIncomplete Migration Found:")
        print(f"  Migration ID: {migration_id}")

        # Get current phase
        current_phase = state_manager.get_current_phase(migration_id)
        print(f"  Current Phase: {current_phase.value if current_phase else 'Unknown'}")

        # Get statistics
        stats = state_manager.get_migration_stats(migration_id)
        print(f"\nProgress:")
        print(f"  Total Files: {stats.get('total_files', 0)}")
        print(f"  Completed: {stats.get('successful_files', 0)}")
        print(f"  Failed: {stats.get('failed_files', 0)}")

        return 0

    except Exception as e:
        logger.error(f"Failed to get status: {e}")
        return 1


def cmd_retry(args: argparse.Namespace) -> int:
    """
    Retry failed files from previous migration

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        logger.info(f"Loading configuration from: {args.config}")
        config = ConfigManager.load(args.config)

        # Setup logging
        setup_logging(config)

        # Initialize modules
        orchestrator = initialize_modules(config)

        # Execute retry
        logger.info("\n" + "=" * 70)
        logger.info("RETRYING FAILED FILES")
        logger.info("=" * 70)

        # Get specific files if provided
        specific_files = args.files if hasattr(args, 'files') and args.files else None
        if specific_files:
            logger.info(f"Retrying specific files: {', '.join(specific_files)}")

        report = orchestrator.retry_failed_files(specific_files=specific_files)

        # Print report
        print_report(report)

        # Save report to file
        report_path = Path("retry_migration_report.json")
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)

        logger.info(f"\nReport saved to: {report_path}")

        if report.failed_files == 0:
            logger.info("\nRetry completed successfully!")
            return 0
        else:
            logger.warning(f"\nRetry completed with {report.failed_files} failures")
            return 1

    except Exception as e:
        logger.critical(f"Retry failed with error: {e}", exc_info=True)
        return 1


def main() -> int:
    """
    Main entry point

    Returns:
        Exit code
    """
    # Create argument parser
    parser = argparse.ArgumentParser(
        description="Obsidian to Notion Migration Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run full migration
  python -m src.main migrate --config config.yaml

  # Run in dry-run mode (no actual changes)
  python -m src.main migrate --config config.yaml --dry-run

  # Test migration with a specific file
  python -m src.main test --config config.yaml --path "Projects/README.md"

  # Test migration with a specific folder
  python -m src.main test --config config.yaml --path "Projects"

  # Test in dry-run mode
  python -m src.main test --config config.yaml --path "Projects" --dry-run

  # Resume interrupted migration
  python -m src.main resume --config config.yaml

  # Rollback a migration
  python -m src.main rollback --config config.yaml --migration-id 6

  # Check migration status
  python -m src.main status --config config.yaml
        """
    )

    # Create subparsers for commands
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Migrate command
    migrate_parser = subparsers.add_parser(
        'migrate',
        help='Run migration from Obsidian to Notion'
    )
    migrate_parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    migrate_parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run in dry-run mode (scan and parse only, no actual migration)'
    )
    migrate_parser.add_argument(
        '--vault-path',
        type=str,
        help='Override vault path from config'
    )

    # Test command (small-scale migration for validation)
    test_parser = subparsers.add_parser(
        'test',
        help='Test migration with specific files or folders'
    )
    test_parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    test_parser.add_argument(
        '--path',
        type=str,
        required=True,
        help='Specific file or folder to migrate (relative to vault root)'
    )
    test_parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run in dry-run mode (scan and parse only)'
    )

    # Resume command
    resume_parser = subparsers.add_parser(
        'resume',
        help='Resume interrupted migration'
    )
    resume_parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )

    # Rollback command
    rollback_parser = subparsers.add_parser(
        'rollback',
        help='Rollback a migration (delete created pages)'
    )
    rollback_parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    rollback_parser.add_argument(
        '--migration-id',
        type=int,
        required=True,
        help='Migration ID to rollback'
    )
    rollback_parser.add_argument(
        '--force',
        action='store_true',
        help='Skip confirmation prompt'
    )

    # Status command
    status_parser = subparsers.add_parser(
        'status',
        help='Show status of incomplete migration'
    )
    status_parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )

    # Retry command
    retry_parser = subparsers.add_parser(
        'retry',
        help='Retry failed files from previous migration'
    )
    retry_parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    retry_parser.add_argument(
        '--files',
        type=str,
        nargs='+',
        help='Specific file names to retry (e.g., "2021年2月.md" "2022年3月.md"). If not specified, retries all failed/pending files.'
    )

    # Parse arguments
    args = parser.parse_args()

    # Execute command
    if args.command == 'migrate':
        return cmd_migrate(args)
    elif args.command == 'test':
        return cmd_test(args)
    elif args.command == 'resume':
        return cmd_resume(args)
    elif args.command == 'rollback':
        return cmd_rollback(args)
    elif args.command == 'status':
        return cmd_status(args)
    elif args.command == 'retry':
        return cmd_retry(args)
    else:
        parser.print_help()
        return 1


if __name__ == '__main__':
    sys.exit(main())

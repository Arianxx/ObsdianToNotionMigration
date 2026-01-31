"""
Configuration Manager Module

This module provides configuration management for the Obsidian to Notion migration tool.
It handles loading configuration from YAML files, environment variables, and provides
type-safe access to all configuration options.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from pathlib import Path
import yaml
import os
import re
from dotenv import load_dotenv


@dataclass
class NotionConfig:
    """Notion API configuration"""
    token: str
    parent_page_id: str
    api_version: str = "2025-09-03"

    def validate(self) -> List[str]:
        """
        Validate Notion configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if not self.token:
            errors.append("Notion token is required")
        elif not (self.token.startswith("secret_") or self.token.startswith("ntn_")):
            errors.append("Notion token should start with 'secret_' (legacy) or 'ntn_' (new format)")
        if not self.parent_page_id:
            errors.append("Notion parent_page_id is required")
        return errors


@dataclass
class VaultConfig:
    """Obsidian Vault configuration"""
    path: str
    include_patterns: List[str] = field(default_factory=lambda: ["**/*.md"])
    exclude_patterns: List[str] = field(default_factory=lambda: [
        ".obsidian/**",
        ".trash/**",
        "Templates/**"
    ])

    def validate(self) -> List[str]:
        """
        Validate Vault configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if not self.path:
            errors.append("Vault path is required")
        elif not Path(self.path).exists():
            errors.append(f"Vault path does not exist: {self.path}")
        elif not Path(self.path).is_dir():
            errors.append(f"Vault path is not a directory: {self.path}")
        return errors


@dataclass
class MigrationConfig:
    """Migration behavior configuration"""
    dry_run: bool = False
    resume_on_failure: bool = True
    create_backup: bool = True
    backup_path: str = "./backup"
    preserve_folder_structure: bool = True
    folder_as_database: bool = False

    def validate(self) -> List[str]:
        """
        Validate Migration configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if self.create_backup and not self.backup_path:
            errors.append("backup_path is required when create_backup is True")
        return errors


@dataclass
class RateLimitConfig:
    """API rate limiting configuration"""
    max_concurrent_requests: int = 3
    requests_per_second: int = 3
    retry_attempts: int = 3
    retry_delay: int = 5
    request_delay: float = 0.3

    def validate(self) -> List[str]:
        """
        Validate Rate Limit configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if self.max_concurrent_requests < 1:
            errors.append("max_concurrent_requests must be >= 1")
        if self.requests_per_second < 1 or self.requests_per_second > 10:
            errors.append("requests_per_second must be between 1 and 10")
        if self.retry_attempts < 0:
            errors.append("retry_attempts must be >= 0")
        if self.request_delay < 0:
            errors.append("request_delay must be >= 0")
        return errors


@dataclass
class ContentConfig:
    """Content processing configuration"""
    preserve_frontmatter: bool = True
    convert_tags: bool = True
    convert_wikilinks: bool = True
    wikilink_mode: str = "url"  # "url" or "mention"
    upload_images: bool = True
    convert_callouts: bool = True
    convert_math: bool = True

    def validate(self) -> List[str]:
        """
        Validate Content configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if self.wikilink_mode not in ["url", "mention"]:
            errors.append("wikilink_mode must be 'url' or 'mention'")
        return errors


@dataclass
class ImageConfig:
    """Image processing configuration"""
    max_size_mb: int = 18
    convert_heic: bool = True
    quality: int = 85
    supported_formats: List[str] = field(default_factory=lambda: [
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".svg", ".tiff"
    ])

    def validate(self) -> List[str]:
        """
        Validate Image configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if self.max_size_mb < 1 or self.max_size_mb > 20:
            errors.append("max_size_mb must be between 1 and 20")
        if self.quality < 1 or self.quality > 100:
            errors.append("quality must be between 1 and 100")
        return errors


@dataclass
class StateConfig:
    """State management configuration"""
    database_path: str = "./migration_state.db"
    enable_checkpointing: bool = True
    checkpoint_interval: int = 10

    def validate(self) -> List[str]:
        """
        Validate State configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if self.checkpoint_interval < 1:
            errors.append("checkpoint_interval must be >= 1")
        return errors


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str = "INFO"
    file: str = "./migration.log"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    console: bool = True
    file_output: bool = True

    def validate(self) -> List[str]:
        """
        Validate Logging configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.level not in valid_levels:
            errors.append(f"log level must be one of {valid_levels}")
        return errors


@dataclass
class ReportingConfig:
    """Reporting configuration"""
    report_path: str = "./migration_report.json"
    generate_html: bool = True
    html_path: str = "./migration_report.html"
    include_errors: bool = True
    include_metrics: bool = True

    def validate(self) -> List[str]:
        """
        Validate Reporting configuration

        Returns:
            List of validation error messages (empty if valid)
        """
        return []


@dataclass
class Config:
    """Main configuration object containing all configuration sections"""
    notion: NotionConfig
    vault: VaultConfig
    migration: MigrationConfig = field(default_factory=MigrationConfig)
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)
    content: ContentConfig = field(default_factory=ContentConfig)
    images: ImageConfig = field(default_factory=ImageConfig)
    state: StateConfig = field(default_factory=StateConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    reporting: ReportingConfig = field(default_factory=ReportingConfig)

    def validate(self) -> List[str]:
        """
        Validate all configuration sections

        Returns:
            List of all validation error messages (empty if valid)
        """
        errors = []
        errors.extend(self.notion.validate())
        errors.extend(self.vault.validate())
        errors.extend(self.migration.validate())
        errors.extend(self.rate_limit.validate())
        errors.extend(self.content.validate())
        errors.extend(self.images.validate())
        errors.extend(self.state.validate())
        errors.extend(self.logging.validate())
        errors.extend(self.reporting.validate())
        return errors

    def is_valid(self) -> bool:
        """
        Check if configuration is valid

        Returns:
            True if configuration is valid, False otherwise
        """
        return len(self.validate()) == 0


class ConfigManager:
    """
    Configuration Manager

    Handles loading, validating, and providing configuration from YAML files
    and environment variables.
    """

    @staticmethod
    def load(config_path: str, env_file: Optional[str] = ".env") -> Config:
        """
        Load configuration from YAML file and environment variables

        Args:
            config_path: Path to YAML configuration file
            env_file: Path to .env file (optional)

        Returns:
            Config object with all configuration loaded

        Raises:
            FileNotFoundError: If configuration file does not exist
            ValueError: If configuration validation fails
        """
        # Load environment variables
        if env_file and Path(env_file).exists():
            load_dotenv(env_file)

        # Load YAML configuration
        config_path_obj = Path(config_path)
        if not config_path_obj.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        # Replace environment variables
        data = ConfigManager._replace_env_vars(data)

        # Create Config object
        config = ConfigManager.from_dict(data)

        # Validate configuration
        errors = config.validate()
        if errors:
            error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            raise ValueError(error_msg)

        return config

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> Config:
        """
        Create Config object from dictionary

        Args:
            data: Configuration dictionary

        Returns:
            Config object
        """
        # Notion configuration
        notion_data = data.get("notion", {})
        notion_config = NotionConfig(
            token=notion_data.get("token", ""),
            parent_page_id=notion_data.get("parent_page_id", ""),
            api_version=notion_data.get("api_version", "2025-09-03")
        )

        # Vault configuration
        vault_data = data.get("vault", {})
        vault_config = VaultConfig(
            path=vault_data.get("path", ""),
            include_patterns=vault_data.get("include_patterns", ["**/*.md"]),
            exclude_patterns=vault_data.get("exclude_patterns", [
                ".obsidian/**", ".trash/**", "Templates/**"
            ])
        )

        # Migration configuration
        migration_data = data.get("migration", {})
        migration_config = MigrationConfig(
            dry_run=migration_data.get("dry_run", False),
            resume_on_failure=migration_data.get("resume_on_failure", True),
            create_backup=migration_data.get("create_backup", True),
            backup_path=migration_data.get("backup_path", "./backup"),
            preserve_folder_structure=migration_data.get("preserve_folder_structure", True),
            folder_as_database=migration_data.get("folder_as_database", False)
        )

        # Rate Limit configuration
        rate_limit_data = data.get("rate_limit", {})
        rate_limit_config = RateLimitConfig(
            max_concurrent_requests=rate_limit_data.get("max_concurrent_requests", 3),
            requests_per_second=rate_limit_data.get("requests_per_second", 3),
            retry_attempts=rate_limit_data.get("retry_attempts", 3),
            retry_delay=rate_limit_data.get("retry_delay", 5),
            request_delay=rate_limit_data.get("request_delay", 0.3)
        )

        # Content configuration
        content_data = data.get("content", {})
        content_config = ContentConfig(
            preserve_frontmatter=content_data.get("preserve_frontmatter", True),
            convert_tags=content_data.get("convert_tags", True),
            convert_wikilinks=content_data.get("convert_wikilinks", True),
            wikilink_mode=content_data.get("wikilink_mode", "url"),
            upload_images=content_data.get("upload_images", True),
            convert_callouts=content_data.get("convert_callouts", True),
            convert_math=content_data.get("convert_math", True)
        )

        # Image configuration
        image_data = data.get("images", {})
        image_config = ImageConfig(
            max_size_mb=image_data.get("max_size_mb", 18),
            convert_heic=image_data.get("convert_heic", True),
            quality=image_data.get("quality", 85),
            supported_formats=image_data.get("supported_formats", [
                ".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".svg", ".tiff"
            ])
        )

        # State configuration
        state_data = data.get("state", {})
        state_config = StateConfig(
            database_path=state_data.get("database_path", "./migration_state.db"),
            enable_checkpointing=state_data.get("enable_checkpointing", True),
            checkpoint_interval=state_data.get("checkpoint_interval", 10)
        )

        # Logging configuration
        logging_data = data.get("logging", {})
        logging_config = LoggingConfig(
            level=logging_data.get("level", "INFO"),
            file=logging_data.get("file", "./migration.log"),
            format=logging_data.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
            console=logging_data.get("console", True),
            file_output=logging_data.get("file_output", True)
        )

        # Reporting configuration
        reporting_data = data.get("reporting", {})
        reporting_config = ReportingConfig(
            report_path=reporting_data.get("report_path", "./migration_report.json"),
            generate_html=reporting_data.get("generate_html", True),
            html_path=reporting_data.get("html_path", "./migration_report.html"),
            include_errors=reporting_data.get("include_errors", True),
            include_metrics=reporting_data.get("include_metrics", True)
        )

        return Config(
            notion=notion_config,
            vault=vault_config,
            migration=migration_config,
            rate_limit=rate_limit_config,
            content=content_config,
            images=image_config,
            state=state_config,
            logging=logging_config,
            reporting=reporting_config
        )

    @staticmethod
    def _replace_env_vars(data: Any) -> Any:
        """
        Recursively replace environment variables in configuration data

        Supports formats: ${VAR_NAME} or $VAR_NAME

        Args:
            data: Configuration data (can be dict, list, str, etc.)

        Returns:
            Data with environment variables replaced
        """
        if isinstance(data, dict):
            return {k: ConfigManager._replace_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [ConfigManager._replace_env_vars(item) for item in data]
        elif isinstance(data, str):
            # Match ${VAR} or $VAR
            pattern = r'\$\{([^}]+)\}|\$([A-Z_][A-Z0-9_]*)'

            def replace_match(match):
                var_name = match.group(1) or match.group(2)
                return os.getenv(var_name, match.group(0))

            return re.sub(pattern, replace_match, data)
        else:
            return data

    @staticmethod
    def create_default_config(output_path: str = "config.yaml") -> None:
        """
        Create a default configuration file

        Args:
            output_path: Path where the configuration file will be created
        """
        default_config = {
            "notion": {
                "token": "${NOTION_TOKEN}",
                "parent_page_id": "${NOTION_PARENT_PAGE_ID}",
                "api_version": "2025-09-03"
            },
            "vault": {
                "path": "/path/to/obsidian/vault",
                "include_patterns": ["**/*.md"],
                "exclude_patterns": [".obsidian/**", ".trash/**", "Templates/**"]
            },
            "migration": {
                "dry_run": False,
                "resume_on_failure": True,
                "create_backup": True,
                "backup_path": "./backup",
                "preserve_folder_structure": True,
                "folder_as_database": False
            },
            "rate_limit": {
                "max_concurrent_requests": 3,
                "requests_per_second": 3,
                "retry_attempts": 3,
                "retry_delay": 5,
                "request_delay": 0.3
            },
            "content": {
                "preserve_frontmatter": True,
                "convert_tags": True,
                "convert_wikilinks": True,
                "wikilink_mode": "url",
                "upload_images": True,
                "convert_callouts": True,
                "convert_math": True
            },
            "images": {
                "max_size_mb": 18,
                "convert_heic": True,
                "quality": 85
            },
            "state": {
                "database_path": "./migration_state.db",
                "enable_checkpointing": True,
                "checkpoint_interval": 10
            },
            "logging": {
                "level": "INFO",
                "file": "./migration.log",
                "console": True,
                "file_output": True
            },
            "reporting": {
                "report_path": "./migration_report.json",
                "generate_html": True,
                "html_path": "./migration_report.html"
            }
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(default_config, f, default_flow_style=False, allow_unicode=True)

        print(f"Default config created: {output_path}")

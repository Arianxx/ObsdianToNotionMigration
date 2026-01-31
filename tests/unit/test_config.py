"""
Unit Tests for ConfigManager

Tests configuration loading, validation, and environment variable replacement.
"""

import pytest
import os
import tempfile
from pathlib import Path
from src.config.manager import (
    ConfigManager,
    Config,
    NotionConfig,
    VaultConfig,
    MigrationConfig,
    RateLimitConfig,
    ContentConfig,
    ImageConfig,
    StateConfig,
    LoggingConfig,
    ReportingConfig
)


@pytest.mark.unit
class TestNotionConfig:
    """Test NotionConfig validation"""

    def test_valid_notion_config(self):
        """Test valid Notion configuration"""
        config = NotionConfig(
            token="secret_test_token",
            parent_page_id="test-page-id"
        )
        errors = config.validate()
        assert len(errors) == 0

    def test_missing_token(self):
        """Test validation fails when token is missing"""
        config = NotionConfig(token="", parent_page_id="test-page-id")
        errors = config.validate()
        assert len(errors) > 0
        assert any("token is required" in e for e in errors)

    def test_invalid_token_format(self):
        """Test validation fails when token doesn't start with 'secret_'"""
        config = NotionConfig(token="invalid_token", parent_page_id="test-page-id")
        errors = config.validate()
        assert any("should start with 'secret_'" in e for e in errors)

    def test_missing_parent_page_id(self):
        """Test validation fails when parent_page_id is missing"""
        config = NotionConfig(token="secret_test", parent_page_id="")
        errors = config.validate()
        assert any("parent_page_id is required" in e for e in errors)


@pytest.mark.unit
class TestVaultConfig:
    """Test VaultConfig validation"""

    def test_valid_vault_config(self, temp_vault):
        """Test valid vault configuration"""
        config = VaultConfig(path=temp_vault)
        errors = config.validate()
        assert len(errors) == 0

    def test_missing_path(self):
        """Test validation fails when path is missing"""
        config = VaultConfig(path="")
        errors = config.validate()
        assert any("path is required" in e for e in errors)

    def test_nonexistent_path(self):
        """Test validation fails when path doesn't exist"""
        config = VaultConfig(path="/nonexistent/path")
        errors = config.validate()
        assert any("does not exist" in e for e in errors)

    def test_path_not_directory(self, temp_config_file):
        """Test validation fails when path is not a directory"""
        config = VaultConfig(path=temp_config_file)
        errors = config.validate()
        assert any("not a directory" in e for e in errors)


@pytest.mark.unit
class TestRateLimitConfig:
    """Test RateLimitConfig validation"""

    def test_valid_rate_limit_config(self):
        """Test valid rate limit configuration"""
        config = RateLimitConfig()
        errors = config.validate()
        assert len(errors) == 0

    def test_invalid_max_concurrent_requests(self):
        """Test validation fails for invalid max_concurrent_requests"""
        config = RateLimitConfig(max_concurrent_requests=0)
        errors = config.validate()
        assert any("max_concurrent_requests must be >= 1" in e for e in errors)

    def test_invalid_requests_per_second(self):
        """Test validation fails for invalid requests_per_second"""
        config = RateLimitConfig(requests_per_second=0)
        errors = config.validate()
        assert any("requests_per_second must be between 1 and 10" in e for e in errors)

        config = RateLimitConfig(requests_per_second=15)
        errors = config.validate()
        assert any("requests_per_second must be between 1 and 10" in e for e in errors)

    def test_invalid_retry_attempts(self):
        """Test validation fails for negative retry_attempts"""
        config = RateLimitConfig(retry_attempts=-1)
        errors = config.validate()
        assert any("retry_attempts must be >= 0" in e for e in errors)


@pytest.mark.unit
class TestContentConfig:
    """Test ContentConfig validation"""

    def test_valid_content_config(self):
        """Test valid content configuration"""
        config = ContentConfig()
        errors = config.validate()
        assert len(errors) == 0

    def test_invalid_wikilink_mode(self):
        """Test validation fails for invalid wikilink_mode"""
        config = ContentConfig(wikilink_mode="invalid")
        errors = config.validate()
        assert any("wikilink_mode must be 'url' or 'mention'" in e for e in errors)

    def test_valid_wikilink_modes(self):
        """Test valid wikilink modes"""
        for mode in ["url", "mention"]:
            config = ContentConfig(wikilink_mode=mode)
            errors = config.validate()
            assert len(errors) == 0


@pytest.mark.unit
class TestImageConfig:
    """Test ImageConfig validation"""

    def test_valid_image_config(self):
        """Test valid image configuration"""
        config = ImageConfig()
        errors = config.validate()
        assert len(errors) == 0

    def test_invalid_max_size_mb(self):
        """Test validation fails for invalid max_size_mb"""
        config = ImageConfig(max_size_mb=0)
        errors = config.validate()
        assert any("max_size_mb must be between 1 and 20" in e for e in errors)

        config = ImageConfig(max_size_mb=25)
        errors = config.validate()
        assert any("max_size_mb must be between 1 and 20" in e for e in errors)

    def test_invalid_quality(self):
        """Test validation fails for invalid quality"""
        config = ImageConfig(quality=0)
        errors = config.validate()
        assert any("quality must be between 1 and 100" in e for e in errors)

        config = ImageConfig(quality=150)
        errors = config.validate()
        assert any("quality must be between 1 and 100" in e for e in errors)


@pytest.mark.unit
class TestLoggingConfig:
    """Test LoggingConfig validation"""

    def test_valid_logging_config(self):
        """Test valid logging configuration"""
        config = LoggingConfig()
        errors = config.validate()
        assert len(errors) == 0

    def test_invalid_log_level(self):
        """Test validation fails for invalid log level"""
        config = LoggingConfig(level="INVALID")
        errors = config.validate()
        assert any("log level must be one of" in e for e in errors)

    def test_valid_log_levels(self):
        """Test all valid log levels"""
        for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            config = LoggingConfig(level=level)
            errors = config.validate()
            assert len(errors) == 0


@pytest.mark.unit
class TestConfigManager:
    """Test ConfigManager functionality"""

    def test_load_valid_config(self, temp_config_file):
        """Test loading a valid configuration file"""
        config = ConfigManager.load(temp_config_file)
        assert config is not None
        assert config.notion.token == "secret_test_token_12345"
        assert config.notion.parent_page_id == "test-page-id-12345"

    def test_load_nonexistent_config(self):
        """Test loading a nonexistent configuration file"""
        with pytest.raises(FileNotFoundError):
            ConfigManager.load("/nonexistent/config.yaml")

    def test_config_validation_on_load(self, temp_vault):
        """Test that validation occurs during load"""
        # Create invalid config
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""notion:
  token: invalid_token
  parent_page_id: test-id
vault:
  path: {}
""".format(temp_vault))
            temp_path = f.name

        try:
            with pytest.raises(ValueError) as exc_info:
                ConfigManager.load(temp_path)
            assert "validation failed" in str(exc_info.value).lower()
        finally:
            os.unlink(temp_path)

    def test_from_dict(self, temp_vault):
        """Test creating Config from dictionary"""
        data = {
            "notion": {
                "token": "secret_test",
                "parent_page_id": "test-id"
            },
            "vault": {
                "path": temp_vault
            }
        }
        config = ConfigManager.from_dict(data)
        assert config.notion.token == "secret_test"
        assert config.vault.path == temp_vault

    def test_env_var_replacement(self, temp_vault):
        """Test environment variable replacement"""
        os.environ["TEST_TOKEN"] = "secret_from_env"
        os.environ["TEST_PAGE_ID"] = "page-from-env"

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(f"""notion:
  token: ${{TEST_TOKEN}}
  parent_page_id: $TEST_PAGE_ID
vault:
  path: {temp_vault}
""")
            temp_path = f.name

        try:
            config = ConfigManager.load(temp_path)
            assert config.notion.token == "secret_from_env"
            assert config.notion.parent_page_id == "page-from-env"
        finally:
            os.unlink(temp_path)
            del os.environ["TEST_TOKEN"]
            del os.environ["TEST_PAGE_ID"]

    def test_default_values(self, temp_vault):
        """Test that default values are applied"""
        data = {
            "notion": {
                "token": "secret_test",
                "parent_page_id": "test-id"
            },
            "vault": {
                "path": temp_vault
            }
        }
        config = ConfigManager.from_dict(data)

        # Check defaults
        assert config.migration.dry_run is False
        assert config.rate_limit.max_concurrent_requests == 3
        assert config.content.convert_wikilinks is True
        assert config.images.max_size_mb == 18
        assert config.logging.level == "INFO"

    def test_config_is_valid(self, temp_vault):
        """Test Config.is_valid() method"""
        # Valid config
        config = Config(
            notion=NotionConfig(token="secret_test", parent_page_id="test-id"),
            vault=VaultConfig(path=temp_vault)
        )
        assert config.is_valid() is True

        # Invalid config
        invalid_config = Config(
            notion=NotionConfig(token="", parent_page_id=""),
            vault=VaultConfig(path="/nonexistent")
        )
        assert invalid_config.is_valid() is False

    def test_create_default_config(self):
        """Test creating default configuration file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "config.yaml")
            ConfigManager.create_default_config(config_path)

            assert os.path.exists(config_path)

            # Verify it contains expected keys
            with open(config_path, 'r') as f:
                content = f.read()
                assert "notion:" in content
                assert "vault:" in content
                assert "migration:" in content

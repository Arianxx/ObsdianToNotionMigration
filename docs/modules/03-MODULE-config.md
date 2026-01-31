# 模块设计：配置管理器 (Config Manager)

## 📋 模块概述

**模块名称**: ConfigManager
**文件路径**: `src/config/config_manager.py`
**职责**: 加载、验证和提供配置，支持 YAML 文件和环境变量

---

## 🎯 功能需求

### 核心功能
1. **配置加载**: 从 YAML 文件加载配置
2. **环境变量**: 支持 .env 文件和系统环境变量
3. **配置验证**: 验证必填字段、类型、取值范围
4. **类型安全**: 使用 dataclass 提供类型安全的访问
5. **默认值**: 提供合理的默认配置
6. **覆盖机制**: 支持命令行参数覆盖配置

### 输入
- YAML 配置文件路径
- .env 环境变量文件（可选）
- 命令行参数（可选）

### 输出
- Config 对象（包含所有配置）

---

## 🏗️ 类设计

```python
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from pathlib import Path
import yaml
import os
from dotenv import load_dotenv

@dataclass
class NotionConfig:
    """Notion 配置"""
    token: str
    parent_page_id: str
    api_version: str = "2025-09-03"

    def validate(self) -> List[str]:
        """验证配置"""
        errors = []
        if not self.token:
            errors.append("Notion token is required")
        if not self.token.startswith("secret_"):
            errors.append("Notion token should start with 'secret_'")
        if not self.parent_page_id:
            errors.append("Notion parent_page_id is required")
        return errors

@dataclass
class VaultConfig:
    """Vault 配置"""
    path: str
    include_patterns: List[str] = field(default_factory=lambda: ["**/*.md"])
    exclude_patterns: List[str] = field(default_factory=lambda: [
        ".obsidian/**",
        ".trash/**",
        "Templates/**"
    ])

    def validate(self) -> List[str]:
        """验证配置"""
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
    """迁移行为配置"""
    dry_run: bool = False
    resume_on_failure: bool = True
    create_backup: bool = True
    backup_path: str = "./backup"
    preserve_folder_structure: bool = True
    folder_as_database: bool = False

    def validate(self) -> List[str]:
        """验证配置"""
        errors = []
        if self.create_backup and not self.backup_path:
            errors.append("backup_path is required when create_backup is True")
        return errors

@dataclass
class RateLimitConfig:
    """速率限制配置"""
    max_concurrent_requests: int = 3
    requests_per_second: int = 3
    retry_attempts: int = 3
    retry_delay: int = 5
    request_delay: float = 0.3

    def validate(self) -> List[str]:
        """验证配置"""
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
    """内容处理配置"""
    preserve_frontmatter: bool = True
    convert_tags: bool = True
    convert_wikilinks: bool = True
    wikilink_mode: str = "url"  # "url" or "mention"
    upload_images: bool = True
    convert_callouts: bool = True
    convert_math: bool = True

    def validate(self) -> List[str]:
        """验证配置"""
        errors = []
        if self.wikilink_mode not in ["url", "mention"]:
            errors.append("wikilink_mode must be 'url' or 'mention'")
        return errors

@dataclass
class ImageConfig:
    """图片处理配置"""
    max_size_mb: int = 18
    convert_heic: bool = True
    quality: int = 85
    supported_formats: List[str] = field(default_factory=lambda: [
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".svg", ".tiff"
    ])

    def validate(self) -> List[str]:
        """验证配置"""
        errors = []
        if self.max_size_mb < 1 or self.max_size_mb > 20:
            errors.append("max_size_mb must be between 1 and 20")
        if self.quality < 1 or self.quality > 100:
            errors.append("quality must be between 1 and 100")
        return errors

@dataclass
class StateConfig:
    """状态管理配置"""
    database_path: str = "./migration_state.db"
    enable_checkpointing: bool = True
    checkpoint_interval: int = 10

    def validate(self) -> List[str]:
        """验证配置"""
        errors = []
        if self.checkpoint_interval < 1:
            errors.append("checkpoint_interval must be >= 1")
        return errors

@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    file: str = "./migration.log"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    console: bool = True
    file_output: bool = True

    def validate(self) -> List[str]:
        """验证配置"""
        errors = []
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.level not in valid_levels:
            errors.append(f"log level must be one of {valid_levels}")
        return errors

@dataclass
class ReportingConfig:
    """报告配置"""
    report_path: str = "./migration_report.json"
    generate_html: bool = True
    html_path: str = "./migration_report.html"
    include_errors: bool = True
    include_metrics: bool = True

    def validate(self) -> List[str]:
        """验证配置"""
        return []

@dataclass
class Config:
    """主配置对象"""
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
        """验证所有配置"""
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
        """检查配置是否有效"""
        return len(self.validate()) == 0


class ConfigManager:
    """配置管理器"""

    @staticmethod
    def load(config_path: str, env_file: Optional[str] = ".env") -> Config:
        """
        加载配置

        Args:
            config_path: YAML 配置文件路径
            env_file: .env 文件路径（可选）

        Returns:
            Config 对象

        Raises:
            FileNotFoundError: 配置文件不存在
            ValueError: 配置验证失败
        """
        # 加载环境变量
        if env_file and Path(env_file).exists():
            load_dotenv(env_file)

        # 加载 YAML 配置
        config_path_obj = Path(config_path)
        if not config_path_obj.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        # 替换环境变量
        data = ConfigManager._replace_env_vars(data)

        # 创建 Config 对象
        config = ConfigManager.from_dict(data)

        # 验证配置
        errors = config.validate()
        if errors:
            error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            raise ValueError(error_msg)

        return config

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> Config:
        """
        从字典创建 Config 对象

        Args:
            data: 配置字典

        Returns:
            Config 对象
        """
        # Notion 配置
        notion_data = data.get("notion", {})
        notion_config = NotionConfig(
            token=notion_data.get("token", ""),
            parent_page_id=notion_data.get("parent_page_id", ""),
            api_version=notion_data.get("api_version", "2025-09-03")
        )

        # Vault 配置
        vault_data = data.get("vault", {})
        vault_config = VaultConfig(
            path=vault_data.get("path", ""),
            include_patterns=vault_data.get("include_patterns", ["**/*.md"]),
            exclude_patterns=vault_data.get("exclude_patterns", [
                ".obsidian/**", ".trash/**", "Templates/**"
            ])
        )

        # Migration 配置
        migration_data = data.get("migration", {})
        migration_config = MigrationConfig(
            dry_run=migration_data.get("dry_run", False),
            resume_on_failure=migration_data.get("resume_on_failure", True),
            create_backup=migration_data.get("create_backup", True),
            backup_path=migration_data.get("backup_path", "./backup"),
            preserve_folder_structure=migration_data.get("preserve_folder_structure", True),
            folder_as_database=migration_data.get("folder_as_database", False)
        )

        # Rate Limit 配置
        rate_limit_data = data.get("rate_limit", {})
        rate_limit_config = RateLimitConfig(
            max_concurrent_requests=rate_limit_data.get("max_concurrent_requests", 3),
            requests_per_second=rate_limit_data.get("requests_per_second", 3),
            retry_attempts=rate_limit_data.get("retry_attempts", 3),
            retry_delay=rate_limit_data.get("retry_delay", 5),
            request_delay=rate_limit_data.get("request_delay", 0.3)
        )

        # Content 配置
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

        # Image 配置
        image_data = data.get("images", {})
        image_config = ImageConfig(
            max_size_mb=image_data.get("max_size_mb", 18),
            convert_heic=image_data.get("convert_heic", True),
            quality=image_data.get("quality", 85),
            supported_formats=image_data.get("supported_formats", [
                ".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".svg", ".tiff"
            ])
        )

        # State 配置
        state_data = data.get("state", {})
        state_config = StateConfig(
            database_path=state_data.get("database_path", "./migration_state.db"),
            enable_checkpointing=state_data.get("enable_checkpointing", True),
            checkpoint_interval=state_data.get("checkpoint_interval", 10)
        )

        # Logging 配置
        logging_data = data.get("logging", {})
        logging_config = LoggingConfig(
            level=logging_data.get("level", "INFO"),
            file=logging_data.get("file", "./migration.log"),
            format=logging_data.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
            console=logging_data.get("console", True),
            file_output=logging_data.get("file_output", True)
        )

        # Reporting 配置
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
        递归替换配置中的环境变量

        支持格式: ${VAR_NAME} 或 $VAR_NAME

        Args:
            data: 配置数据（可以是 dict, list, str 等）

        Returns:
            替换后的数据
        """
        import re

        if isinstance(data, dict):
            return {k: ConfigManager._replace_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [ConfigManager._replace_env_vars(item) for item in data]
        elif isinstance(data, str):
            # 匹配 ${VAR} 或 $VAR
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
        创建默认配置文件

        Args:
            output_path: 输出文件路径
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

        print(f"✅ Default config created: {output_path}")
```

---

## 🧪 测试用例

```python
import pytest
from pathlib import Path
import tempfile
import os

class TestConfigManager:
    @pytest.fixture
    def temp_config_file(self):
        """创建临时配置文件"""
        config_content = """
notion:
  token: secret_test_token
  parent_page_id: test-page-id

vault:
  path: /tmp/test_vault
  include_patterns:
    - "**/*.md"
  exclude_patterns:
    - ".obsidian/**"

migration:
  dry_run: false
  resume_on_failure: true

rate_limit:
  max_concurrent_requests: 3
  requests_per_second: 3

content:
  convert_wikilinks: true
  wikilink_mode: url

images:
  max_size_mb: 18
  quality: 85
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            return f.name

    def test_load_valid_config(self, temp_config_file):
        """测试加载有效配置"""
        # 创建测试 vault 目录
        Path("/tmp/test_vault").mkdir(exist_ok=True)

        config = ConfigManager.load(temp_config_file)

        assert config.notion.token == "secret_test_token"
        assert config.vault.path == "/tmp/test_vault"
        assert config.images.quality == 85

        # 清理
        os.unlink(temp_config_file)
        Path("/tmp/test_vault").rmdir()

    def test_load_with_env_vars(self, temp_config_file):
        """测试环境变量替换"""
        os.environ["NOTION_TOKEN"] = "secret_from_env"

        config_content = """
notion:
  token: ${NOTION_TOKEN}
  parent_page_id: test-page-id

vault:
  path: /tmp/test_vault
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(config_content)
            temp_file = f.name

        Path("/tmp/test_vault").mkdir(exist_ok=True)
        config = ConfigManager.load(temp_file)

        assert config.notion.token == "secret_from_env"

        # 清理
        os.unlink(temp_file)
        Path("/tmp/test_vault").rmdir()
        del os.environ["NOTION_TOKEN"]

    def test_validation_missing_token(self):
        """测试缺少必填字段"""
        config = Config(
            notion=NotionConfig(token="", parent_page_id="test"),
            vault=VaultConfig(path="/tmp/test")
        )

        errors = config.validate()
        assert len(errors) > 0
        assert any("token" in e.lower() for e in errors)

    def test_validation_invalid_quality(self):
        """测试无效的图片质量"""
        config = Config(
            notion=NotionConfig(token="secret_test", parent_page_id="test"),
            vault=VaultConfig(path="/tmp/test"),
            images=ImageConfig(quality=150)  # 超出范围
        )

        errors = config.validate()
        assert any("quality" in e.lower() for e in errors)

    def test_validation_invalid_wikilink_mode(self):
        """测试无效的 wikilink 模式"""
        config = Config(
            notion=NotionConfig(token="secret_test", parent_page_id="test"),
            vault=VaultConfig(path="/tmp/test"),
            content=ContentConfig(wikilink_mode="invalid")
        )

        errors = config.validate()
        assert any("wikilink_mode" in e.lower() for e in errors)

    def test_create_default_config(self):
        """测试创建默认配置"""
        with tempfile.NamedTemporaryFile(suffix='.yaml', delete=False) as f:
            temp_file = f.name

        ConfigManager.create_default_config(temp_file)

        assert Path(temp_file).exists()

        # 验证可以加载
        with open(temp_file, 'r') as f:
            data = yaml.safe_load(f)

        assert "notion" in data
        assert "vault" in data

        os.unlink(temp_file)
```

---

## 📊 使用示例

```python
from config.config_manager import ConfigManager

# 1. 加载配置
config = ConfigManager.load("config.yaml")

# 2. 访问配置
print(f"Vault path: {config.vault.path}")
print(f"Notion token: {config.notion.token[:10]}...")
print(f"Image quality: {config.images.quality}")

# 3. 验证配置
if not config.is_valid():
    errors = config.validate()
    print("Configuration errors:")
    for error in errors:
        print(f"  - {error}")
    exit(1)

# 4. 使用配置
if config.migration.dry_run:
    print("Running in dry-run mode")

if config.content.convert_wikilinks:
    print(f"Wikilink mode: {config.content.wikilink_mode}")

# 5. 创建默认配置
ConfigManager.create_default_config("my_config.yaml")
```

---

## 🔧 命令行集成

```python
import click
from config.config_manager import ConfigManager

@click.command()
@click.option('--config', default='config.yaml', help='Config file path')
@click.option('--dry-run', is_flag=True, help='Dry run mode')
@click.option('--vault-path', help='Override vault path')
def migrate(config, dry_run, vault_path):
    """Run migration"""
    # 加载配置
    cfg = ConfigManager.load(config)

    # 命令行覆盖
    if dry_run:
        cfg.migration.dry_run = True
    if vault_path:
        cfg.vault.path = vault_path

    # 验证
    if not cfg.is_valid():
        click.echo("Configuration errors:", err=True)
        for error in cfg.validate():
            click.echo(f"  - {error}", err=True)
        exit(1)

    # 执行迁移
    click.echo(f"Starting migration from {cfg.vault.path}")
    # ...
```

---

## 📝 依赖接口

### 输入依赖
- `config.yaml`: YAML 配置文件
- `.env`: 环境变量文件（可选）

### 输出接口
- `ConfigManager.load()`: 加载配置
- `Config` 对象: 提供类型安全的配置访问

### 外部依赖
- `pyyaml`: YAML 解析
- `python-dotenv`: 环境变量加载

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31
**可并发开发**: ✅ 是（无依赖）

# 模块设计：主编排器 (Migration Orchestrator)

## 📋 模块概述

**模块名称**: MigrationOrchestrator
**文件路径**: `src/orchestrator/migration_orchestrator.py`
**职责**: 协调所有模块，执行完整的迁移流程，处理错误和恢复

---

## 🎯 功能需求

### 核心功能
1. **流程编排**: 按阶段执行迁移（扫描 → 解析 → 上传 → 创建 → 填充 → 验证）
2. **状态管理**: 记录每个阶段的进度，支持断点续传
3. **错误处理**: 单个文件失败不影响整体，记录错误继续执行
4. **并发控制**: 在速率限制内最大化并发
5. **进度跟踪**: 实时显示进度和 ETA
6. **报告生成**: 生成详细的迁移报告

### 输入
- 配置对象: `Config`

### 输出
- 迁移报告: `MigrationReport`

---

## 🏗️ 类设计

```python
from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum
import time
from datetime import datetime

class MigrationPhase(Enum):
    """迁移阶段"""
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
    """迁移报告"""
    migration_id: int
    started_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: float
    phase: MigrationPhase

    # 文件统计
    total_files: int
    successful_files: int
    failed_files: int
    skipped_files: int

    # 图片统计
    total_images: int
    uploaded_images: int
    failed_images: int

    # 链接统计
    total_links: int
    resolved_links: int
    broken_links: List[str]

    # 错误列表
    errors: List[Dict[str, str]]

    # 性能指标
    avg_file_time: float
    api_calls: int

    def success_rate(self) -> float:
        """成功率"""
        if self.total_files == 0:
            return 0.0
        return self.successful_files / self.total_files

    def to_dict(self) -> Dict:
        """转换为字典"""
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
    """主编排器"""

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
        初始化编排器

        Args:
            config: 配置对象
            state_manager: 状态管理器
            vault_scanner: Vault 扫描器
            markdown_parser: Markdown 解析器
            notion_converter: Notion 转换器
            image_uploader: 图片上传器
            notion_client: Notion 客户端
        """
        self.config = config
        self.state = state_manager
        self.scanner = vault_scanner
        self.parser = markdown_parser
        self.converter = notion_converter
        self.uploader = image_uploader
        self.notion = notion_client

        # 运行时数据
        self.migration_id: Optional[int] = None
        self.start_time: Optional[datetime] = None
        self.page_id_map: Dict[str, str] = {}  # {note_name: page_id}
        self.upload_map: Dict[str, str] = {}   # {image_path: upload_id}

    def run_migration(self, dry_run: bool = False) -> MigrationReport:
        """
        执行完整迁移

        Args:
            dry_run: 是否为试运行（不实际创建）

        Returns:
            MigrationReport
        """
        pass

    def resume_migration(self) -> MigrationReport:
        """
        恢复中断的迁移

        Returns:
            MigrationReport
        """
        pass

    def rollback(self, migration_id: int) -> bool:
        """
        回滚迁移

        Args:
            migration_id: 迁移 ID

        Returns:
            是否成功
        """
        pass

    # 各阶段方法
    def _phase_scan(self) -> List[FileMetadata]:
        """阶段1：扫描 Vault"""
        pass

    def _phase_parse(self, files: List[FileMetadata]) -> Dict[str, ParsedContent]:
        """阶段2：解析 Markdown"""
        pass

    def _phase_upload_images(self, parsed_data: Dict[str, ParsedContent]) -> Dict[str, str]:
        """阶段3：上传图片"""
        pass

    def _phase_create_pages(self, files: List[FileMetadata]) -> Dict[str, str]:
        """阶段4：创建页面"""
        pass

    def _phase_populate_content(
        self,
        parsed_data: Dict[str, ParsedContent]
    ) -> None:
        """阶段5：填充内容"""
        pass

    def _phase_verify(self) -> Dict[str, any]:
        """阶段6：验证结果"""
        pass

    def _generate_report(self) -> MigrationReport:
        """生成迁移报告"""
        pass
```

---

## 🔧 详细实现

### 1. 主流程

```python
def run_migration(self, dry_run: bool = False) -> MigrationReport:
    """
    执行完整迁移

    Args:
        dry_run: 是否为试运行（不实际创建）

    Returns:
        MigrationReport
    """
    self.start_time = datetime.now()

    try:
        # 初始化迁移记录
        self.migration_id = self.state.create_migration(
            vault_path=self.config.vault_path,
            notion_parent_id=self.config.notion_parent_page_id
        )

        logger.info(f"🚀 Starting migration #{self.migration_id}")
        logger.info(f"Vault: {self.config.vault_path}")
        logger.info(f"Dry run: {dry_run}")

        # 阶段1：扫描
        logger.info("\n" + "="*60)
        logger.info("Phase 1: Scanning Vault")
        logger.info("="*60)
        self.state.update_phase(self.migration_id, MigrationPhase.SCANNING)
        files = self._phase_scan()
        logger.info(f"✅ Found {len(files)} markdown files")

        # 阶段2：解析
        logger.info("\n" + "="*60)
        logger.info("Phase 2: Parsing Markdown")
        logger.info("="*60)
        self.state.update_phase(self.migration_id, MigrationPhase.PARSING)
        parsed_data = self._phase_parse(files)
        logger.info(f"✅ Parsed {len(parsed_data)} files")

        if dry_run:
            logger.info("\n🔍 Dry run mode - stopping here")
            return self._generate_report()

        # 阶段3：上传图片
        logger.info("\n" + "="*60)
        logger.info("Phase 3: Uploading Images")
        logger.info("="*60)
        self.state.update_phase(self.migration_id, MigrationPhase.UPLOADING_IMAGES)
        self.upload_map = self._phase_upload_images(parsed_data)
        logger.info(f"✅ Uploaded {len(self.upload_map)} images")

        # 阶段4：创建页面
        logger.info("\n" + "="*60)
        logger.info("Phase 4: Creating Pages")
        logger.info("="*60)
        self.state.update_phase(self.migration_id, MigrationPhase.CREATING_PAGES)
        self.page_id_map = self._phase_create_pages(files)
        logger.info(f"✅ Created {len(self.page_id_map)} pages")

        # 阶段5：填充内容
        logger.info("\n" + "="*60)
        logger.info("Phase 5: Populating Content")
        logger.info("="*60)
        self.state.update_phase(self.migration_id, MigrationPhase.POPULATING_CONTENT)
        self._phase_populate_content(parsed_data)
        logger.info(f"✅ Populated content")

        # 阶段6：验证
        logger.info("\n" + "="*60)
        logger.info("Phase 6: Verifying")
        logger.info("="*60)
        self.state.update_phase(self.migration_id, MigrationPhase.VERIFYING)
        verification = self._phase_verify()
        logger.info(f"✅ Verification complete")

        # 完成
        self.state.update_phase(self.migration_id, MigrationPhase.COMPLETED)
        logger.info("\n" + "="*60)
        logger.info("✅ Migration Completed Successfully!")
        logger.info("="*60)

        return self._generate_report()

    except Exception as e:
        logger.critical(f"❌ Migration failed: {e}", exc_info=True)
        self.state.update_phase(self.migration_id, MigrationPhase.FAILED)
        raise

    finally:
        # 清理资源
        self.state.checkpoint()
```

### 2. 各阶段实现

```python
def _phase_scan(self) -> List[FileMetadata]:
    """
    阶段1：扫描 Vault

    Returns:
        文件元数据列表
    """
    files = self.scanner.scan(self.config.vault_path)

    # 保存到状态数据库
    for file in files:
        self.state.save_file_metadata(
            migration_id=self.migration_id,
            file_metadata=file
        )

    return files


def _phase_parse(self, files: List[FileMetadata]) -> Dict[str, ParsedContent]:
    """
    阶段2：解析 Markdown

    Args:
        files: 文件元数据列表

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

            # 解析图片路径
            note_dir = os.path.dirname(file.path)
            for img_ref in parsed.images:
                img_ref.resolved_path = self.uploader.resolve_image_path(
                    img_ref.file_name,
                    note_dir
                )

            parsed_data[file.path] = parsed

            # 保存解析结果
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
    阶段3：上传图片

    Args:
        parsed_data: 解析后的内容

    Returns:
        {image_path: upload_id}
    """
    # 收集所有图片引用
    all_images = []
    for parsed in parsed_data.values():
        all_images.extend(parsed.images)

    # 批量上传
    upload_map = self.uploader.upload_all(
        all_images,
        max_workers=self.config.max_concurrent_requests
    )

    # 保存上传记录
    for img_path, upload_id in upload_map.items():
        self.state.save_image_upload(img_path, upload_id)

    return upload_map


def _phase_create_pages(self, files: List[FileMetadata]) -> Dict[str, str]:
    """
    阶段4：创建页面

    Args:
        files: 文件元数据列表

    Returns:
        {note_name: page_id}
    """
    from tqdm import tqdm
    import time

    page_id_map = {}

    # 按依赖顺序排序（被引用的先创建）
    sorted_files = self._topological_sort(files)

    for file in tqdm(sorted_files, desc="Creating pages"):
        try:
            # 创建页面
            page_id = self.notion.create_page(
                title=file.name,
                parent_id=self.config.notion_parent_page_id
            )

            page_id_map[file.name] = page_id

            # 保存映射
            self.state.save_page_mapping(file.path, page_id)
            self.state.mark_file_completed(file.path, page_id)

            # 速率限制
            time.sleep(self.config.rate_limit_delay)

        except Exception as e:
            logger.error(f"Failed to create page for {file.name}: {e}")
            self.state.mark_file_failed(file.path, str(e))

    return page_id_map


def _phase_populate_content(
    self,
    parsed_data: Dict[str, ParsedContent]
) -> None:
    """
    阶段5：填充内容

    Args:
        parsed_data: 解析后的内容
    """
    from tqdm import tqdm
    import time

    for file_path, parsed in tqdm(parsed_data.items(), desc="Populating content"):
        try:
            # 获取页面 ID
            file_name = os.path.basename(file_path).replace('.md', '')
            page_id = self.page_id_map.get(file_name)

            if not page_id:
                logger.warning(f"Page ID not found for {file_name}, skipping")
                continue

            # 转换为 Notion blocks
            blocks = self.converter.convert(
                parsed=parsed,
                page_id_map=self.page_id_map,
                upload_map=self.upload_map
            )

            # 分批添加（100 blocks/request）
            for i in range(0, len(blocks), 100):
                batch = blocks[i:i+100]
                self.notion.append_blocks(page_id, batch)
                time.sleep(self.config.rate_limit_delay)

        except Exception as e:
            logger.error(f"Failed to populate {file_path}: {e}")
            self.state.mark_file_failed(file_path, str(e))


def _phase_verify(self) -> Dict[str, any]:
    """
    阶段6：验证结果

    Returns:
        验证结果
    """
    verification = {
        "pages_created": len(self.page_id_map),
        "images_uploaded": len(self.upload_map),
        "broken_links": [],
        "missing_images": []
    }

    # 验证链接
    for note_name, page_id in self.page_id_map.items():
        try:
            # 检查页面是否存在
            page = self.notion.get_page(page_id)
            if not page:
                verification["broken_links"].append(note_name)
        except Exception as e:
            logger.warning(f"Failed to verify page {note_name}: {e}")

    return verification
```

### 3. 辅助方法

```python
def _topological_sort(self, files: List[FileMetadata]) -> List[FileMetadata]:
    """
    拓扑排序：被引用的文件先创建

    Args:
        files: 文件列表

    Returns:
        排序后的文件列表
    """
    from collections import defaultdict, deque

    # 构建依赖图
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

    # 拓扑排序（Kahn 算法）
    queue = deque([f.name for f in files if in_degree[f.name] == 0])
    sorted_names = []

    while queue:
        node = queue.popleft()
        sorted_names.append(node)

        for neighbor in graph[node]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    # 转换回文件对象
    sorted_files = [file_map[name] for name in sorted_names if name in file_map]

    # 处理循环依赖（剩余的文件）
    remaining = [f for f in files if f.name not in sorted_names]
    sorted_files.extend(remaining)

    return sorted_files


def _generate_report(self) -> MigrationReport:
    """
    生成迁移报告

    Returns:
        MigrationReport
    """
    end_time = datetime.now()
    duration = (end_time - self.start_time).total_seconds()

    # 从状态数据库获取统计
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

    # 保存报告
    self._save_report(report)

    return report


def _save_report(self, report: MigrationReport) -> None:
    """保存报告到文件"""
    import json

    report_path = Path(self.config.report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)

    logger.info(f"📊 Report saved to: {report_path}")
```

### 4. 恢复和回滚

```python
def resume_migration(self) -> MigrationReport:
    """
    恢复中断的迁移

    Returns:
        MigrationReport
    """
    # 查找未完成的迁移
    migration_id = self.state.get_incomplete_migration()

    if not migration_id:
        raise ValueError("No incomplete migration found")

    self.migration_id = migration_id
    self.start_time = self.state.get_migration_start_time(migration_id)

    logger.info(f"🔄 Resuming migration #{migration_id}")

    # 获取当前阶段
    current_phase = self.state.get_current_phase(migration_id)

    # 加载已完成的数据
    self.page_id_map = self.state.get_page_mappings(migration_id)
    self.upload_map = self.state.get_image_uploads(migration_id)

    # 从当前阶段继续
    if current_phase == MigrationPhase.SCANNING:
        return self.run_migration()
    elif current_phase == MigrationPhase.PARSING:
        files = self.state.get_scanned_files(migration_id)
        parsed_data = self._phase_parse(files)
        # 继续后续阶段...
    # ... 其他阶段

    return self._generate_report()


def rollback(self, migration_id: int) -> bool:
    """
    回滚迁移（删除创建的页面）

    Args:
        migration_id: 迁移 ID

    Returns:
        是否成功
    """
    logger.warning(f"⚠️  Rolling back migration #{migration_id}")

    # 获取所有创建的页面
    page_ids = self.state.get_created_pages(migration_id)

    success_count = 0
    fail_count = 0

    for page_id in page_ids:
        try:
            self.notion.delete_page(page_id)
            success_count += 1
        except Exception as e:
            logger.error(f"Failed to delete page {page_id}: {e}")
            fail_count += 1

    logger.info(f"Rollback complete: {success_count} deleted, {fail_count} failed")

    # 清理数据库记录
    self.state.delete_migration(migration_id)

    return fail_count == 0
```

---

## 🧪 测试用例

```python
import pytest
from unittest.mock import Mock, patch

class TestMigrationOrchestrator:
    @pytest.fixture
    def orchestrator(self):
        mock_config = Mock()
        mock_state = Mock()
        mock_scanner = Mock()
        mock_parser = Mock()
        mock_converter = Mock()
        mock_uploader = Mock()
        mock_notion = Mock()

        return MigrationOrchestrator(
            config=mock_config,
            state_manager=mock_state,
            vault_scanner=mock_scanner,
            markdown_parser=mock_parser,
            notion_converter=mock_converter,
            image_uploader=mock_uploader,
            notion_client=mock_notion
        )

    def test_run_migration_dry_run(self, orchestrator):
        """测试 dry run 模式"""
        orchestrator.scanner.scan.return_value = []
        orchestrator.state.create_migration.return_value = 1

        report = orchestrator.run_migration(dry_run=True)

        assert report.migration_id == 1
        assert orchestrator.notion.create_page.call_count == 0

    def test_topological_sort(self, orchestrator):
        """测试拓扑排序"""
        # 创建测试文件
        file_a = FileMetadata(path="/a.md", name="a", ...)
        file_b = FileMetadata(path="/b.md", name="b", ...)
        file_c = FileMetadata(path="/c.md", name="c", ...)

        # b 引用 a, c 引用 b
        # 期望顺序: a, b, c

        sorted_files = orchestrator._topological_sort([file_c, file_b, file_a])

        assert sorted_files[0].name == "a"
        assert sorted_files[1].name == "b"
        assert sorted_files[2].name == "c"
```

---

## 📊 使用示例

```python
from orchestrator.migration_orchestrator import MigrationOrchestrator
from config.config_manager import ConfigManager

# 加载配置
config = ConfigManager.load("config.yaml")

# 初始化所有模块
state_manager = StateManager(config.state_db)
vault_scanner = VaultScanner()
markdown_parser = MarkdownParser()
notion_converter = NotionConverter()
image_uploader = ImageUploader(notion_client, config.vault_path)
notion_client = NotionClient(config.notion_token)

# 创建编排器
orchestrator = MigrationOrchestrator(
    config=config,
    state_manager=state_manager,
    vault_scanner=vault_scanner,
    markdown_parser=markdown_parser,
    notion_converter=notion_converter,
    image_uploader=image_uploader,
    notion_client=notion_client
)

# 执行迁移
report = orchestrator.run_migration(dry_run=False)

# 打印报告
print(f"✅ Migration completed!")
print(f"Success rate: {report.success_rate():.2%}")
print(f"Files: {report.successful_files}/{report.total_files}")
print(f"Images: {report.uploaded_images}/{report.total_images}")
print(f"Duration: {report.duration_seconds:.1f}s")
```

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31
**可并发开发**: ⚠️ 需要其他模块接口定义完成后开发

# 系统架构设计

## 📐 架构概述

本项目采用**分层模块化架构**，将迁移流程分解为独立的、可测试的模块。

### 设计原则

1. **单一职责**: 每个模块只负责一个明确的功能
2. **依赖倒置**: 高层模块不依赖低层模块，都依赖抽象接口
3. **开闭原则**: 对扩展开放，对修改关闭
4. **接口隔离**: 使用小而专注的接口
5. **依赖注入**: 通过构造函数注入依赖

---

## 🏛️ 分层架构

```
┌─────────────────────────────────────────────────────────┐
│                    Presentation Layer                    │
│                    (CLI / 用户界面)                       │
│                                                           │
│  - 命令行参数解析                                          │
│  - 进度显示                                               │
│  - 用户交互                                               │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                   Orchestration Layer                    │
│                   (编排层 - 业务逻辑)                      │
│                                                           │
│  - MigrationOrchestrator: 协调整个迁移流程                │
│  - 阶段管理                                               │
│  - 错误处理和恢复                                          │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                     Service Layer                        │
│                    (服务层 - 核心功能)                     │
│                                                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ VaultScanner │  │MarkdownParser│  │ImageUploader │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │NotionConverter│  │NotionClient  │  │StateManager  │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                   Infrastructure Layer                   │
│                   (基础设施层 - 外部依赖)                  │
│                                                           │
│  - Notion API Client                                     │
│  - SQLite Database                                       │
│  - File System                                           │
│  - Logging System                                        │
└─────────────────────────────────────────────────────────┘
```

---

## 🔄 数据流设计

### 完整迁移流程

```
┌─────────────┐
│   START     │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────┐
│ Phase 1: SCAN & ANALYZE                 │
│                                         │
│ VaultScanner.scan()                     │
│  ├─ 遍历 vault 目录                      │
│  ├─ 收集所有 .md 文件                    │
│  ├─ 提取基本元数据                       │
│  └─ 保存到 StateManager                 │
│                                         │
│ Output: List[FileMetadata]              │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│ Phase 2: PARSE & EXTRACT                │
│                                         │
│ For each file:                          │
│   MarkdownParser.parse()                │
│    ├─ 解析 frontmatter                  │
│    ├─ 提取 wikilinks                    │
│    ├─ 提取图片引用                       │
│    ├─ 提取标签                          │
│    └─ 保存到 StateManager               │
│                                         │
│ DependencyGraph.build()                 │
│  └─ 构建笔记依赖关系图                   │
│                                         │
│ Output: ParsedContent, DependencyGraph  │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│ Phase 3: UPLOAD IMAGES                  │
│                                         │
│ ImageUploader.upload_all()              │
│  ├─ 去重（基于文件哈希）                  │
│  ├─ 格式转换（HEIC → JPEG）              │
│  ├─ 压缩（>20MB）                        │
│  ├─ 并发上传（速率限制内）                │
│  └─ 记录 upload_id 映射                 │
│                                         │
│ Output: Dict[image_path, upload_id]     │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│ Phase 4: CREATE PAGES                   │
│                                         │
│ TopologicalSort(DependencyGraph)        │
│  └─ 按依赖顺序排序                       │
│                                         │
│ For each file (in order):               │
│   NotionClient.create_page()            │
│    ├─ 创建空页面                        │
│    ├─ 设置标题                          │
│    ├─ 设置父页面（保留层级）              │
│    └─ 记录 page_id 映射                 │
│                                         │
│ Output: Dict[note_name, page_id]        │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│ Phase 5: POPULATE CONTENT               │
│                                         │
│ For each file:                          │
│   NotionConverter.convert()             │
│    ├─ 替换 wikilinks → Notion links     │
│    ├─ 替换图片引用 → upload_ids         │
│    ├─ 转换 Markdown → Notion blocks     │
│    └─ 处理特殊语法                       │
│                                         │
│   NotionClient.append_blocks()          │
│    ├─ 分批添加（100 blocks/request）     │
│    ├─ 速率限制                          │
│    └─ 错误重试                          │
│                                         │
│ Output: Migrated pages                  │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│ Phase 6: VERIFY & REPORT                │
│                                         │
│ Verifier.verify()                       │
│  ├─ 检查所有页面创建成功                  │
│  ├─ 验证链接完整性                       │
│  ├─ 验证图片显示                         │
│  └─ 生成迁移报告                         │
│                                         │
│ Output: MigrationReport                 │
└──────────────┬──────────────────────────┘
               │
               ▼
         ┌─────────┐
         │   END   │
         └─────────┘
```

---

## 🧩 模块交互图

```
┌──────────────────────────────────────────────────────────────┐
│                    MigrationOrchestrator                      │
│                                                               │
│  + run_migration()                                            │
│  + resume_migration()                                         │
│  + rollback()                                                 │
└───────┬──────────────────────────────────────────────────────┘
        │
        │ 依赖
        ▼
┌─────────────────┐
│  ConfigManager  │◄──────────────────────────────────────┐
│                 │                                        │
│  + get_config() │                                        │
│  + validate()   │                                        │
└─────────────────┘                                        │
        │                                                  │
        │ 提供配置                                          │
        ▼                                                  │
┌─────────────────┐      ┌─────────────────┐             │
│  StateManager   │◄────►│  VaultScanner   │             │
│                 │      │                 │             │
│  + save_state() │      │  + scan()       │             │
│  + get_state()  │      │  + get_files()  │             │
│  + checkpoint() │      └─────────────────┘             │
└────────┬────────┘                                       │
         │                                                │
         │ 状态查询                                        │
         ▼                                                │
┌─────────────────┐      ┌─────────────────┐             │
│ MarkdownParser  │      │ ImageUploader   │             │
│                 │      │                 │             │
│  + parse()      │      │  + upload()     │             │
│  + extract_*()  │      │  + optimize()   │             │
└────────┬────────┘      └────────┬────────┘             │
         │                        │                      │
         │ 解析结果                │ upload_id            │
         ▼                        ▼                      │
┌─────────────────┐      ┌─────────────────┐             │
│NotionConverter  │      │  NotionClient   │◄────────────┘
│                 │      │                 │
│  + convert()    │─────►│  + create_page()│
│  + to_blocks()  │      │  + append()     │
└─────────────────┘      │  + upload_file()│
                         └─────────────────┘
                                  │
                                  │ API 调用
                                  ▼
                         ┌─────────────────┐
                         │  RateLimiter    │
                         │                 │
                         │  + acquire()    │
                         │  + wait()       │
                         └─────────────────┘
```

---

## 📦 模块职责

### 1. ConfigManager (配置管理器)
**职责**: 加载、验证和提供配置
**输入**: config.yaml, .env
**输出**: Config 对象
**依赖**: 无

### 2. StateManager (状态管理器)
**职责**: 持久化迁移状态，支持断点续传
**输入**: 迁移事件
**输出**: 状态查询结果
**依赖**: SQLite

### 3. VaultScanner (Vault 扫描器)
**职责**: 扫描 Obsidian vault，收集文件信息
**输入**: vault_path
**输出**: List[FileMetadata]
**依赖**: 文件系统

### 4. MarkdownParser (Markdown 解析器)
**职责**: 解析 Markdown 文件，提取结构化信息
**输入**: markdown_content
**输出**: ParsedContent (links, images, tags, etc.)
**依赖**: markdown-it-py

### 5. NotionConverter (Notion 转换器)
**职责**: 将 Markdown 转换为 Notion blocks
**输入**: ParsedContent, mappings
**输出**: List[NotionBlock]
**依赖**: MarkdownParser

### 6. ImageUploader (图片上传器)
**职责**: 上传图片到 Notion
**输入**: image_path
**输出**: upload_id
**依赖**: NotionClient, Pillow

### 7. NotionClient (Notion 客户端)
**职责**: 封装 Notion API 调用
**输入**: API 请求
**输出**: API 响应
**依赖**: notion-client, RateLimiter

### 8. MigrationOrchestrator (主编排器)
**职责**: 协调所有模块，执行完整迁移流程
**输入**: Config
**输出**: MigrationReport
**依赖**: 所有其他模块

---

## 🔌 接口设计

### 核心接口

```python
# 配置接口
class IConfigProvider:
    def get_vault_path(self) -> str: ...
    def get_notion_token(self) -> str: ...
    def get_parent_page_id(self) -> str: ...
    def get_rate_limit(self) -> int: ...

# 状态管理接口
class IStateManager:
    def save_file_state(self, file_path: str, state: FileState) -> None: ...
    def get_file_state(self, file_path: str) -> Optional[FileState]: ...
    def get_pending_files(self) -> List[str]: ...
    def checkpoint(self) -> None: ...

# 解析器接口
class IMarkdownParser:
    def parse(self, content: str) -> ParsedContent: ...
    def extract_wikilinks(self, content: str) -> List[str]: ...
    def extract_images(self, content: str) -> List[str]: ...

# 转换器接口
class INotionConverter:
    def convert(self, content: ParsedContent) -> List[NotionBlock]: ...
    def replace_links(self, content: str, mapping: Dict) -> str: ...

# Notion 客户端接口
class INotionClient:
    def create_page(self, title: str, parent_id: str) -> str: ...
    def append_blocks(self, page_id: str, blocks: List[NotionBlock]) -> None: ...
    def upload_file(self, file_path: str) -> str: ...
```

---

## 🗄️ 数据模型

### 核心数据结构

```python
@dataclass
class FileMetadata:
    """文件元数据"""
    path: str
    name: str
    size: int
    modified_at: datetime
    folder: str
    hash: str

@dataclass
class ParsedContent:
    """解析后的内容"""
    raw_content: str
    frontmatter: Dict[str, Any]
    wikilinks: List[WikiLink]
    images: List[ImageRef]
    tags: List[str]
    blocks: List[MarkdownBlock]

@dataclass
class WikiLink:
    """双向链接"""
    target: str
    display: Optional[str]
    heading: Optional[str]
    start_pos: int
    end_pos: int

@dataclass
class ImageRef:
    """图片引用"""
    ref_text: str  # ![[image.png]]
    file_name: str
    resolved_path: Optional[str]
    start_pos: int
    end_pos: int

@dataclass
class NotionBlock:
    """Notion 块"""
    type: str
    content: Dict[str, Any]
    children: Optional[List['NotionBlock']]

@dataclass
class FileState:
    """文件迁移状态"""
    file_path: str
    status: str  # pending, processing, completed, failed
    notion_page_id: Optional[str]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

@dataclass
class MigrationReport:
    """迁移报告"""
    total_files: int
    successful: int
    failed: int
    skipped: int
    total_images: int
    uploaded_images: int
    total_links: int
    resolved_links: int
    broken_links: List[str]
    errors: List[Dict[str, str]]
    duration: float
```

---

## 🔄 状态机设计

### 文件迁移状态机

```
┌─────────┐
│ PENDING │ (初始状态)
└────┬────┘
     │
     │ start_processing()
     ▼
┌────────────┐
│ PROCESSING │
└─────┬──────┘
      │
      ├─ success() ──────► ┌───────────┐
      │                    │ COMPLETED │
      │                    └───────────┘
      │
      └─ fail() ─────────► ┌─────────┐
                           │ FAILED  │
                           └────┬────┘
                                │
                                │ retry()
                                ▼
                           ┌─────────┐
                           │ PENDING │
                           └─────────┘
```

### 迁移阶段状态机

```
┌──────────┐
│ NOT_STARTED │
└──────┬───────┘
       │
       ▼
┌──────────┐
│ SCANNING │
└──────┬───┘
       │
       ▼
┌──────────┐
│ PARSING  │
└──────┬───┘
       │
       ▼
┌──────────────┐
│ UPLOADING_IMAGES │
└──────┬───────────┘
       │
       ▼
┌──────────────┐
│ CREATING_PAGES │
└──────┬─────────┘
       │
       ▼
┌──────────────────┐
│ POPULATING_CONTENT │
└──────┬─────────────┘
       │
       ▼
┌──────────┐
│ VERIFYING │
└──────┬───┘
       │
       ▼
┌───────────┐
│ COMPLETED │
└───────────┘
```

---

## 🔐 错误处理策略

### 错误分类

1. **可恢复错误** (Recoverable)
   - 网络超时
   - 速率限制
   - 临时 API 错误
   - **策略**: 重试（指数退避）

2. **不可恢复错误** (Non-recoverable)
   - 认证失败
   - 权限不足
   - 文件不存在
   - **策略**: 记录错误，跳过文件，继续处理

3. **致命错误** (Fatal)
   - 配置错误
   - 数据库损坏
   - 磁盘空间不足
   - **策略**: 停止迁移，报告错误

### 错误处理流程

```python
def process_file(file_path: str) -> Result:
    max_retries = 3
    retry_count = 0

    while retry_count < max_retries:
        try:
            # 处理文件
            result = migrate_file(file_path)
            return Result.success(result)

        except RecoverableError as e:
            retry_count += 1
            wait_time = 2 ** retry_count  # 指数退避
            logger.warning(f"Retry {retry_count}/{max_retries}: {e}")
            time.sleep(wait_time)

        except NonRecoverableError as e:
            logger.error(f"Skipping file {file_path}: {e}")
            return Result.failure(e)

        except FatalError as e:
            logger.critical(f"Fatal error: {e}")
            raise

    return Result.failure("Max retries exceeded")
```

---

## 🚀 性能优化

### 并发策略

```python
# 图片上传：并发处理（受速率限制）
with ThreadPoolExecutor(max_workers=3) as executor:
    futures = {executor.submit(upload_image, img): img for img in images}
    for future in as_completed(futures):
        result = future.result()

# 页面创建：顺序处理（保证依赖顺序）
for file in sorted_files:
    create_page(file)

# 内容填充：并发处理（独立操作）
with ThreadPoolExecutor(max_workers=3) as executor:
    futures = {executor.submit(populate_content, page): page for page in pages}
```

### 缓存策略

```python
# 图片上传缓存（避免重复上传）
image_cache: Dict[str, str] = {}  # {file_hash: upload_id}

# 页面 ID 缓存（快速链接解析）
page_id_cache: Dict[str, str] = {}  # {note_name: page_id}

# 解析结果缓存（避免重复解析）
parse_cache: Dict[str, ParsedContent] = {}  # {file_hash: parsed}
```

### 批处理策略

```python
# Notion API 批量操作
def append_blocks_batch(page_id: str, blocks: List[NotionBlock]):
    # 每次最多 100 blocks
    for i in range(0, len(blocks), 100):
        batch = blocks[i:i+100]
        notion.blocks.children.append(page_id, children=batch)
        rate_limiter.wait()
```

---

## 📊 监控和日志

### 日志级别

```python
# DEBUG: 详细的调试信息
logger.debug(f"Parsing file: {file_path}")

# INFO: 正常流程信息
logger.info(f"Created page: {page_title}")

# WARNING: 警告信息（可恢复）
logger.warning(f"Image not found: {image_path}, skipping")

# ERROR: 错误信息（文件失败）
logger.error(f"Failed to migrate {file_path}: {error}")

# CRITICAL: 致命错误（迁移中止）
logger.critical(f"Database connection lost")
```

### 指标收集

```python
@dataclass
class Metrics:
    files_processed: int = 0
    files_succeeded: int = 0
    files_failed: int = 0
    images_uploaded: int = 0
    links_resolved: int = 0
    api_calls: int = 0
    api_errors: int = 0
    total_duration: float = 0.0

    def success_rate(self) -> float:
        return self.files_succeeded / self.files_processed if self.files_processed > 0 else 0.0
```

---

## 🧪 可测试性设计

### 依赖注入

```python
class MigrationOrchestrator:
    def __init__(
        self,
        config: IConfigProvider,
        state_manager: IStateManager,
        scanner: IVaultScanner,
        parser: IMarkdownParser,
        converter: INotionConverter,
        uploader: IImageUploader,
        notion_client: INotionClient
    ):
        self.config = config
        self.state_manager = state_manager
        # ... 其他依赖
```

### Mock 友好

```python
# 测试时可以注入 Mock 对象
mock_notion_client = Mock(spec=INotionClient)
mock_notion_client.create_page.return_value = "mock-page-id"

orchestrator = MigrationOrchestrator(
    config=test_config,
    notion_client=mock_notion_client,
    # ... 其他 mocks
)
```

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31

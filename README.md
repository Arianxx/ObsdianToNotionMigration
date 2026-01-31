# Obsidian to Notion Migration Tool

完整的 Obsidian 笔记迁移到 Notion 的自动化工具。

## 📖 目录

- [项目概述](#项目概述)
- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [完整目录结构](#完整目录结构)
- [核心模块与API](#核心模块与api)
- [安装与配置](#安装与配置)
- [使用指南](#使用指南)
- [迁移流程](#迁移流程)
- [测试报告](#测试报告)
- [故障排除](#故障排除)
- [性能指标](#性能指标)
- [贡献指南](#贡献指南)

---

## 项目概述

这是一个生产级的 Obsidian 到 Notion 迁移工具，采用模块化分层架构设计，支持大规模笔记库的自动化迁移。项目经过完整的单元测试和集成测试，测试覆盖率达到 74%，包含 244 个测试用例，生产就绪度评分 94/100。

### 技术栈

- **语言**: Python 3.9+
- **核心依赖**: notion-client, PyYAML, Pillow, markdown-it-py
- **测试框架**: pytest, pytest-cov, pytest-mock
- **架构模式**: 分层模块化架构 + 依赖注入

### 项目统计

- **代码行数**: ~3000+ 行
- **模块数量**: 8 个核心模块
- **测试用例**: 244 个（100% 通过率）
- **测试覆盖率**: 74% 整体，核心模块 85%+
- **支持格式**: Markdown, 图片, 链接, 标签, 元数据

---

## 核心特性

### ✅ 完整迁移能力
- **Markdown 格式**: 标题、段落、列表、代码块、引用、表格
- **图片处理**: 自动上传、压缩、格式转换（支持 PNG, JPG, GIF, HEIC）
- **链接转换**: Wikilinks `[[note]]` → Notion 页面链接
- **标签系统**: Obsidian tags → Notion multi-select 属性
- **元数据映射**: YAML frontmatter → Notion 页面属性

### ✅ 高级功能
- **断点续传**: SQLite 状态管理，失败后可恢复
- **并发处理**: 线程池并发上传图片，拓扑排序处理依赖
- **速率限制**: 滑动窗口算法，遵守 Notion API 限制（3 req/s）
- **干运行模式**: 分析 vault 结构，不实际迁移
- **回滚功能**: 支持删除已创建的页面
- **详细报告**: JSON 格式的完整迁移报告

### ✅ 生产级质量
- **错误处理**: 完善的异常处理和重试机制
- **日志系统**: 多级别日志，支持文件和控制台输出
- **配置验证**: YAML 配置文件验证和环境变量支持
- **测试覆盖**: 单元测试 + 集成测试 + E2E 测试框架

---

## 系统架构

### 分层架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                    Presentation Layer                        │
│                      (CLI Interface)                         │
│                        src/main.py                           │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                  Orchestration Layer                         │
│              (MigrationOrchestrator)                         │
│         - 6-Phase Migration Pipeline                         │
│         - State Management                                   │
│         - Error Handling & Retry                             │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                    Service Layer                             │
│  ┌──────────────┬──────────────┬──────────────┬──────────┐ │
│  │VaultScanner  │MarkdownParser│NotionConverter│ImageUploader│
│  └──────────────┴──────────────┴──────────────┴──────────┘ │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                 Infrastructure Layer                         │
│  ┌──────────────┬──────────────┬──────────────┐            │
│  │NotionClient  │StateManager  │ConfigManager │            │
│  │(API Wrapper) │(SQLite DB)   │(YAML Config) │            │
│  └──────────────┴──────────────┴──────────────┘            │
└─────────────────────────────────────────────────────────────┘
```

### 6 阶段迁移流程

```
SCANNING → PARSING → UPLOADING_IMAGES → CREATING_PAGES → POPULATING_CONTENT → VERIFYING
   │           │              │                  │                  │               │
   ▼           ▼              ▼                  ▼                  ▼               ▼
扫描文件    解析Markdown    上传图片          创建页面          填充内容        验证结果
```

### 核心算法

1. **拓扑排序** (Kahn's Algorithm): 解析文件依赖关系，确保按正确顺序创建页面
2. **滑动窗口限流**: 精确控制 API 请求速率，避免 429 错误
3. **并发图片上传**: ThreadPoolExecutor 并发上传，提升性能
4. **增量状态管理**: SQLite 记录每个文件状态，支持断点续传

---

## 完整目录结构

```
obsidian-to-notion-migration/
│
├── 📄 README.md                            # 项目主文档（1334 行）
├── 📄 LICENSE                              # MIT 开源协议
├── 📄 CHANGELOG.md                         # 版本更新日志
├── 📄 CONTRIBUTING.md                      # 贡献指南
├── 📄 PROJECT-STRUCTURE.md                 # 目录结构详细说明
├── 📄 .gitignore                           # Git 忽略配置
├── 📄 .env.example                         # 环境变量示例
├── 📄 config.example.yaml                  # 配置文件示例
├── 📄 requirements.txt                     # Python 依赖清单
├── 📄 pytest.ini                           # pytest 配置
├── 📄 .coveragerc                          # 覆盖率配置
│
├── 📂 src/                                 # 源代码目录
│   ├── 📄 main.py                          # CLI 入口 (505 行)
│   ├── 📂 config/                          # 配置管理模块
│   ├── 📂 scanner/                         # Vault 扫描模块
│   ├── 📂 parser/                          # Markdown 解析模块
│   ├── 📂 converter/                       # Notion 转换模块
│   ├── 📂 image_uploader/                  # 图片上传模块
│   ├── 📂 notion_client/                   # Notion API 客户端
│   ├── 📂 state/                           # 状态管理模块
│   └── 📂 orchestrator/                    # 编排器模块
│
├── 📂 tests/                               # 测试目录
│   ├── 📄 conftest.py                      # pytest fixtures
│   ├── 📂 unit/                            # 单元测试 (244 tests)
│   ├── 📂 integration/                     # 集成测试
│   ├── 📂 e2e/                             # E2E 测试（预留）
│   └── 📂 fixtures/                        # 测试数据
│
├── 📂 docs/                                # 文档目录
│   ├── 📄 README.md                        # 文档索引
│   ├── 📂 architecture/                    # 架构文档（5 篇）
│   │   ├── 00-PROJECT-OVERVIEW.md
│   │   ├── 01-ARCHITECTURE.md
│   │   ├── 02-API-DEPENDENCIES.md
│   │   ├── 11-ERROR-HANDLING.md
│   │   └── 12-TESTING-STRATEGY.md
│   ├── 📂 modules/                         # 模块文档（5 篇）
│   │   ├── 03-MODULE-config.md
│   │   ├── 04-MODULE-scanner.md
│   │   ├── 05-06-08-09-MODULES.md
│   │   ├── 07-MODULE-image-uploader.md
│   │   └── 10-MODULE-orchestrator.md
│   ├── 📂 reports/                         # 报告文档（8 篇）
│   │   ├── PROJECT-COMPLETION-REPORT.md
│   │   ├── FINAL-TEST-REPORT.md
│   │   └── ...
│   └── 📂 guides/                          # 使用指南（4 篇）
│       ├── MAIN-USAGE-GUIDE.md
│       └── ...
│
├── 📂 examples/                            # 示例文件
│   └── config.example.yaml
│
├── 📂 scripts/                             # 实用脚本
│   └── quickstart.py                       # 快速开始脚本
│
├── 📂 data/                                # 数据目录
│   └── state/                              # SQLite 数据库
│
├── 📂 logs/                                # 日志目录
│
└── 📂 htmlcov/                             # 测试覆盖率报告
```

> 💡 **提示**: 查看 [PROJECT-STRUCTURE.md](PROJECT-STRUCTURE.md) 获取完整的目录结构说明

---

## 核心模块与API

### 1. ConfigManager (配置管理器)

**位置**: `src/config/manager.py`

**职责**: 加载、验证和管理配置文件

**主要接口**:
```python
class ConfigManager:
    @staticmethod
    def load(config_path: str) -> Config:
        """加载配置文件"""

    @staticmethod
    def validate(config: Config) -> bool:
        """验证配置有效性"""

    @staticmethod
    def from_dict(data: dict) -> Config:
        """从字典创建配置对象"""
```

**配置结构**:
```python
@dataclass
class Config:
    notion: NotionConfig          # Notion API 配置
    vault: VaultConfig            # Vault 路径配置
    migration: MigrationConfig    # 迁移选项
    rate_limit: RateLimitConfig   # 速率限制
    content: ContentConfig        # 内容处理
    images: ImageConfig           # 图片处理
    metadata_mapping: dict        # 元数据映射
    state: StateConfig            # 状态管理
    logging: LoggingConfig        # 日志配置
    verification: VerificationConfig  # 验证选项
    reporting: ReportingConfig    # 报告配置
    performance: PerformanceConfig    # 性能配置
```

---

### 2. VaultScanner (Vault 扫描器)

**位置**: `src/scanner/vault_scanner.py`

**职责**: 扫描 Obsidian vault，发现所有 Markdown 文件

**主要接口**:
```python
class VaultScanner:
    def scan(self, vault_path: str,
             exclude_patterns: List[str] = None) -> List[VaultFile]:
        """扫描 vault 并返回文件列表"""

    def get_file_info(self, file_path: str) -> VaultFile:
        """获取单个文件信息"""

    def filter_files(self, files: List[VaultFile],
                     filters: dict) -> List[VaultFile]:
        """根据条件过滤文件"""
```

**返回数据结构**:
```python
@dataclass
class VaultFile:
    path: str                    # 文件绝对路径
    relative_path: str           # 相对于 vault 的路径
    name: str                    # 文件名（不含扩展名）
    size: int                    # 文件大小（字节）
    modified_time: float         # 修改时间戳
    tags: List[str]              # 文件标签
```

---

### 3. MarkdownParser (Markdown 解析器)

**位置**: `src/parser/markdown_parser.py`

**职责**: 解析 Markdown 文件，提取内容、元数据、链接

**主要接口**:
```python
class MarkdownParser:
    def parse(self, file_path: str) -> ParsedDocument:
        """解析 Markdown 文件"""

    def extract_frontmatter(self, content: str) -> dict:
        """提取 YAML frontmatter"""

    def extract_wikilinks(self, content: str) -> List[str]:
        """提取 [[wikilinks]]"""

    def extract_images(self, content: str) -> List[ImageReference]:
        """提取图片引用"""

    def extract_tags(self, content: str) -> List[str]:
        """提取 #tags"""
```

**返回数据结构**:
```python
@dataclass
class ParsedDocument:
    title: str                   # 文档标题
    content: str                 # Markdown 内容
    frontmatter: dict            # YAML 元数据
    wikilinks: List[str]         # 内部链接列表
    images: List[ImageReference] # 图片引用列表
    tags: List[str]              # 标签列表
    headings: List[Heading]      # 标题结构
```

---

### 4. NotionConverter (Notion 转换器)

**位置**: `src/converter/notion_converter.py`

**职责**: 将 Markdown 内容转换为 Notion blocks

**主要接口**:
```python
class NotionConverter:
    def convert(self, parsed_doc: ParsedDocument) -> List[dict]:
        """转换为 Notion blocks"""

    def convert_heading(self, level: int, text: str) -> dict:
        """转换标题"""

    def convert_paragraph(self, text: str) -> dict:
        """转换段落"""

    def convert_list(self, items: List[str], ordered: bool) -> List[dict]:
        """转换列表"""

    def convert_code_block(self, code: str, language: str) -> dict:
        """转换代码块"""

    def convert_table(self, table_data: List[List[str]]) -> List[dict]:
        """转换表格（转为列表）"""
```

**支持的 Markdown 元素**:
- 标题 (H1-H6) → `heading_1`, `heading_2`, `heading_3`
- 段落 → `paragraph`
- 列表 → `bulleted_list_item`, `numbered_list_item`
- 代码块 → `code`
- 引用 → `quote`
- 分隔线 → `divider`
- 任务列表 → `to_do`
- Callouts → `callout`

---

### 5. ImageUploader (图片上传器)

**位置**: `src/image_uploader/uploader.py`

**职责**: 上传图片到 Notion，处理压缩和格式转换

**主要接口**:
```python
class ImageUploader:
    def upload(self, image_path: str) -> str:
        """上传单个图片，返回 Notion URL"""

    def upload_batch(self, image_paths: List[str]) -> Dict[str, str]:
        """批量上传图片（并发）"""

    def compress_image(self, image_path: str,
                       max_size_mb: float) -> str:
        """压缩图片"""

    def convert_heic(self, heic_path: str) -> str:
        """转换 HEIC 格式"""
```

**图片处理流程**:
1. 检查文件大小
2. 如果超过限制，压缩图片
3. 如果是 HEIC 格式，转换为 JPG
4. 上传到 Notion
5. 返回 Notion 图片 URL

---

### 6. NotionClient (Notion API 客户端)

**位置**: `src/notion_client/client.py`

**职责**: 封装 Notion API，提供速率限制和错误处理

**主要接口**:
```python
class NotionClient:
    def create_page(self, parent_id: str, title: str,
                    properties: dict = None) -> dict:
        """创建页面"""

    def append_blocks(self, page_id: str, blocks: List[dict]) -> dict:
        """追加 blocks 到页面"""

    def update_page(self, page_id: str, properties: dict) -> dict:
        """更新页面属性"""

    def delete_page(self, page_id: str) -> dict:
        """删除页面（归档）"""

    def upload_file(self, file_path: str) -> str:
        """上传文件，返回 URL"""

    def search_pages(self, query: str) -> List[dict]:
        """搜索页面"""
```

**速率限制**:
- 使用滑动窗口算法
- 默认 3 requests/second
- 自动重试 429 错误
- 指数退避策略

---

### 7. StateManager (状态管理器)

**位置**: `src/state/manager.py`

**职责**: 管理迁移状态，支持断点续传

**主要接口**:
```python
class StateManager:
    def create_migration(self) -> int:
        """创建新的迁移记录"""

    def update_phase(self, migration_id: int, phase: MigrationPhase):
        """更新迁移阶段"""

    def record_file(self, migration_id: int, file_path: str,
                    status: FileStatus, notion_page_id: str = None):
        """记录文件处理状态"""

    def get_incomplete_migration(self) -> Optional[int]:
        """获取未完成的迁移 ID"""

    def get_pending_files(self, migration_id: int) -> List[str]:
        """获取待处理文件列表"""

    def rollback(self, migration_id: int) -> List[str]:
        """获取需要删除的页面 ID 列表"""
```

**数据库表结构**:
```sql
-- migrations 表
CREATE TABLE migrations (
    id INTEGER PRIMARY KEY,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    phase TEXT,
    status TEXT
);

-- files 表
CREATE TABLE files (
    id INTEGER PRIMARY KEY,
    migration_id INTEGER,
    file_path TEXT,
    status TEXT,
    notion_page_id TEXT,
    error_message TEXT,
    processed_time TIMESTAMP
);
```

---

### 8. MigrationOrchestrator (迁移编排器)

**位置**: `src/orchestrator/orchestrator.py`

**职责**: 协调所有模块，执行完整的迁移流程

**主要接口**:
```python
class MigrationOrchestrator:
    def run_migration(self, dry_run: bool = False) -> MigrationReport:
        """执行完整迁移"""

    def resume_migration(self) -> MigrationReport:
        """恢复中断的迁移"""

    def rollback(self, migration_id: int) -> bool:
        """回滚迁移"""

    def get_status(self) -> dict:
        """获取当前状态"""
```

**迁移流程**:
```python
def run_migration(self):
    # Phase 1: SCANNING
    files = self.vault_scanner.scan(vault_path)

    # Phase 2: PARSING
    parsed_docs = [self.markdown_parser.parse(f) for f in files]

    # Phase 3: UPLOADING_IMAGES
    image_urls = self.image_uploader.upload_batch(all_images)

    # Phase 4: CREATING_PAGES
    # 拓扑排序，按依赖顺序创建
    sorted_files = self._topological_sort(parsed_docs)
    for doc in sorted_files:
        page = self.notion_client.create_page(...)

    # Phase 5: POPULATING_CONTENT
    for doc in parsed_docs:
        blocks = self.notion_converter.convert(doc)
        self.notion_client.append_blocks(page_id, blocks)

    # Phase 6: VERIFYING
    self._verify_migration()

    return MigrationReport(...)
```

---

## 📋 系统要求

- Python 3.9+
- Notion 账号和 Integration Token
- 稳定的网络连接
- 磁盘空间: 至少 vault 大小的 2 倍（用于临时文件）

## 🚀 安装与配置

### 1. 安装依赖

```bash
# 克隆或下载项目
cd obsidian-to-notion-migration

# 安装核心依赖
pip install -r requirements.txt

# 或使用虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**依赖清单**:
```
notion-client==2.2.1      # Notion API 客户端
pyyaml==6.0.1             # YAML 配置解析
pillow==10.2.0            # 图片处理
markdown-it-py==3.0.0     # Markdown 解析
python-frontmatter==1.1.0 # Frontmatter 提取
requests==2.31.0          # HTTP 请求
tqdm==4.66.1              # 进度条
python-dotenv==1.0.0      # 环境变量
```

### 2. 配置 Notion Integration

1. 访问 https://www.notion.so/my-integrations
2. 点击 **"New integration"**
3. 设置名称（如 "Obsidian Migration"）
4. 设置权限:
   - ✅ Read content
   - ✅ Insert content
   - ✅ Update content
5. 复制 **"Internal Integration Secret"** (以 `secret_` 开头)
6. 在目标 Notion 页面:
   - 点击右上角 **"..."**
   - 选择 **"Add connections"**
   - 选择你刚创建的 integration

### 3. 获取 Parent Page ID

在 Notion 中打开目标父页面，从 URL 中提取 Page ID:

```
https://www.notion.so/My-Workspace-abc123def456?v=...
                                  ^^^^^^^^^^^^
                                  这就是 Page ID
```

完整格式: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

### 4. 配置文件设置

```bash
# 复制配置示例
cp config.example.yaml config.yaml

# 编辑配置文件
nano config.yaml  # 或使用你喜欢的编辑器
```

**最小配置示例**:
```yaml
notion:
  token: "${NOTION_TOKEN}"                    # 或直接填写 token
  parent_page_id: "${NOTION_PARENT_PAGE_ID}"  # 或直接填写 page ID
  api_version: "2022-06-28"

vault:
  path: "/path/to/your/obsidian/vault"
  exclude_patterns:
    - ".obsidian/**"
    - ".trash/**"

migration:
  dry_run: false
  batch_size: 10

rate_limit:
  requests_per_second: 3
  max_retries: 3

images:
  max_size_mb: 20
  quality: 85
  supported_formats: ["png", "jpg", "jpeg", "gif", "webp"]

state:
  database_path: "data/state/migration.db"

logging:
  level: "INFO"
  file: "logs/migration.log"
  console: true
  file_output: true
```

### 5. 环境变量（可选）

如果不想在配置文件中硬编码敏感信息:

```bash
# 创建 .env 文件
cat > .env << EOF
NOTION_TOKEN=secret_xxxxxxxxxxxxx
NOTION_PARENT_PAGE_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
EOF

# 配置文件中使用环境变量
# notion:
#   token: "${NOTION_TOKEN}"
#   parent_page_id: "${NOTION_PARENT_PAGE_ID}"
```

---

## 使用指南

### CLI 命令参考

#### 1. 完整迁移

```bash
# 基本用法
python -m src.main migrate --config config.yaml

# 指定 vault 路径
python -m src.main migrate --config config.yaml --vault-path /path/to/vault

# 干运行模式（不实际迁移，仅分析）
python -m src.main migrate --config config.yaml --dry-run
```

#### 2. 恢复中断的迁移

```bash
# 从上次中断处继续
python -m src.main resume --config config.yaml
```

#### 3. 查看迁移状态

```bash
# 检查是否有未完成的迁移
python -m src.main status --config config.yaml
```

#### 4. 回滚迁移

```bash
# 删除指定迁移创建的所有页面
python -m src.main rollback --config config.yaml --migration-id 1

# 跳过确认提示
python -m src.main rollback --config config.yaml --migration-id 1 --force
```

### 完整使用流程

#### 步骤 1: 试运行（强烈推荐）

```bash
# 分析 vault，不实际迁移
python -m src.main migrate --config config.yaml --dry-run

# 查看分析报告
cat migration_report.json
```

报告内容示例:
```json
{
  "migration_id": 1,
  "phase": "SCANNING",
  "total_files": 150,
  "total_images": 45,
  "total_links": 320,
  "estimated_duration": "8-10 minutes",
  "warnings": [
    "Found 3 broken wikilinks",
    "2 images exceed 20MB limit"
  ]
}
```

#### 步骤 2: 正式迁移

```bash
# 开始迁移
python -m src.main migrate --config config.yaml

# 在另一个终端实时查看日志
tail -f logs/migration.log
```

#### 步骤 3: 处理中断（如果需要）

如果迁移中断（网络问题、API 限制等）:

```bash
# 检查状态
python -m src.main status --config config.yaml

# 恢复迁移
python -m src.main resume --config config.yaml
```

#### 步骤 4: 验证结果

```bash
# 查看最终报告
cat migration_report.json

# 检查日志中的错误
grep "ERROR" logs/migration.log

# 查看覆盖率报告（如果运行了测试）
open htmlcov/index.html
```

---

## 迁移流程

### 6 阶段详解

#### Phase 1: SCANNING (扫描)
- 扫描 vault 目录
- 发现所有 `.md` 文件
- 应用排除规则
- 收集文件元数据

**输出**: 文件列表 + 基本信息

#### Phase 2: PARSING (解析)
- 解析每个 Markdown 文件
- 提取 YAML frontmatter
- 识别 wikilinks `[[note]]`
- 提取图片引用 `![[image.png]]`
- 提取标签 `#tag`
- 构建依赖图

**输出**: 解析后的文档对象 + 依赖关系图

#### Phase 3: UPLOADING_IMAGES (上传图片)
- 并发上传所有图片
- 自动压缩超大图片
- 转换 HEIC 格式
- 记录图片 URL 映射

**输出**: 图片路径 → Notion URL 映射表

#### Phase 4: CREATING_PAGES (创建页面)
- 拓扑排序文件（按依赖顺序）
- 创建 Notion 页面（仅标题）
- 记录页面 ID 映射
- 遵守速率限制

**输出**: 文件名 → Notion Page ID 映射表

#### Phase 5: POPULATING_CONTENT (填充内容)
- 转换 Markdown → Notion blocks
- 替换 wikilinks 为 Notion 链接
- 替换图片引用为 Notion 图片
- 追加 blocks 到页面
- 设置页面属性（标签、元数据）

**输出**: 完整的 Notion 页面

#### Phase 6: VERIFYING (验证)
- 验证所有页面已创建
- 检查链接完整性
- 统计成功/失败数量
- 生成最终报告

**输出**: 迁移报告 JSON

### 数据流图

```
Obsidian Vault
      │
      ▼
┌─────────────┐
│  Scanning   │ → List[VaultFile]
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Parsing   │ → List[ParsedDocument]
└──────┬──────┘
       │
       ├──────────────────┐
       │                  │
       ▼                  ▼
┌─────────────┐    ┌─────────────┐
│Upload Images│    │Build Dep    │
│             │    │Graph        │
└──────┬──────┘    └──────┬──────┘
       │                  │
       │                  ▼
       │           ┌─────────────┐
       │           │Topological  │
       │           │Sort         │
       │           └──────┬──────┘
       │                  │
       ▼                  ▼
┌──────────────────────────────┐
│    Create Pages (ordered)    │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│    Populate Content          │
│  - Convert Markdown          │
│  - Replace Links             │
│  - Replace Images            │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│         Verify               │
└──────────────┬───────────────┘
               │
               ▼
        Notion Workspace
```

---

## 测试报告

### 测试覆盖率统计

**最终测试报告** (2026-01-31):

```
总测试数: 244
通过: 244 (100%)
失败: 0
跳过: 0

整体覆盖率: 74%
核心模块覆盖率: 85%+
```

### 模块测试详情

| 模块 | 测试数 | 覆盖率 | 状态 |
|------|--------|--------|------|
| ConfigManager | 28 | 92% | ✅ |
| VaultScanner | 32 | 88% | ✅ |
| MarkdownParser | 45 | 91% | ✅ |
| NotionConverter | 52 | 87% | ✅ |
| ImageUploader | 31 | 85% | ✅ |
| NotionClient | 29 | 83% | ✅ |
| StateManager | 18 | 89% | ✅ |
| Orchestrator | 9 | 72% | ✅ |

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定模块测试
pytest tests/unit/test_parser.py -v

# 查看覆盖率
pytest --cov=src --cov-report=html tests/

# 查看覆盖率报告
open htmlcov/index.html

# 运行集成测试
pytest tests/integration/ -v

# 运行特定测试
pytest tests/unit/test_parser.py::test_extract_wikilinks -v
```

### 测试类型

1. **单元测试** (`tests/unit/`): 测试单个模块功能
2. **集成测试** (`tests/integration/`): 测试模块间交互
3. **E2E 测试** (`tests/e2e/`): 端到端流程测试（需要真实 Notion API）

---

## 🔧 开发指南

### 模块化设计

每个模块都是独立的，可以并发开发：

1. **ConfigManager** - 配置管理
2. **VaultScanner** - 扫描 Obsidian vault
3. **MarkdownParser** - 解析 Markdown
4. **NotionConverter** - 转换为 Notion blocks
5. **ImageUploader** - 上传图片
6. **NotionClient** - Notion API 封装
7. **StateManager** - 状态管理
8. **MigrationOrchestrator** - 主编排器

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定模块测试
pytest tests/unit/test_image_uploader.py -v

# 查看覆盖率
pytest --cov=src --cov-report=html tests/

# 查看覆盖率报告
open htmlcov/index.html
```

### 代码规范

```bash
# 格式化代码
black src/

# 检查代码质量
flake8 src/

# 类型检查
mypy src/
```

---

## ⚠️ 已知限制

### Notion API 限制
- 速率限制：3 requests/second
- 单次请求最多 100 blocks
- 文件大小最大 20 MB
- Block 嵌套最多 2 层

### 格式转换限制
- 表格转换为列表（Notion API 不支持原生表格）
- Callouts 样式选项有限
- 超过 3 层的嵌套可能显示异常
- 数学公式需要 LaTeX 格式

### 不支持的功能
- Block references `^block-id`
- Dataview 查询
- Canvas 文件
- PDF 嵌入（转为文件附件）
- 音频/视频嵌入（仅支持链接）

---

## 🐛 故障排除

### 常见问题

#### Q1: 速率限制错误 (429 Too Many Requests)

**症状**: 日志中出现 `RateLimitError: 429`

**解决方案**:
```yaml
# 在 config.yaml 中降低请求速率
rate_limit:
  requests_per_second: 2  # 从 3 降到 2
  max_retries: 5          # 增加重试次数
```

#### Q2: 图片上传失败

**症状**: `ImageUploadError: File too large`

**解决方案**:
```yaml
# 启用自动压缩
images:
  max_size_mb: 15         # 降低限制
  quality: 75             # 降低质量以减小文件大小
  auto_compress: true
```

或手动压缩图片:
```bash
# 使用 ImageMagick 批量压缩
find vault/images -name "*.jpg" -exec convert {} -quality 80 {} \;
```

#### Q3: Wikilink 无法解析

**症状**: 报告中显示 `broken_links: ["Note Name"]`

**原因**:
- 文件名大小写不匹配
- 文件不在 vault 中
- 使用了别名 `[[Note|Alias]]`

**解决方案**:
```bash
# 检查文件是否存在
find /path/to/vault -iname "*note name*"

# 在配置中启用大小写不敏感匹配
content:
  case_insensitive_links: true
```

#### Q4: 迁移中断

**症状**: 进程意外终止

**解决方案**:
```bash
# 1. 检查状态
python -m src.main status --config config.yaml

# 2. 查看日志
tail -100 logs/migration.log

# 3. 恢复迁移
python -m src.main resume --config config.yaml
```

#### Q5: 内存不足

**症状**: `MemoryError` 或进程被 killed

**解决方案**:
```yaml
# 减小批处理大小
migration:
  batch_size: 5           # 从 10 降到 5

performance:
  max_concurrent_uploads: 3  # 减少并发数
```

#### Q6: Notion API Token 无效

**症状**: `Unauthorized: Invalid token`

**解决方案**:
1. 检查 token 是否正确复制（包含 `secret_` 前缀）
2. 确认 integration 有正确的权限
3. 确认目标页面已连接 integration

```bash
# 测试 token
curl -X GET https://api.notion.com/v1/users/me \
  -H "Authorization: Bearer secret_xxxxx" \
  -H "Notion-Version: 2022-06-28"
```

### 调试技巧

#### 启用详细日志

```yaml
logging:
  level: "DEBUG"          # 从 INFO 改为 DEBUG
  console: true
  file_output: true
```

#### 使用 Python 调试器

```bash
# 在代码中添加断点
import pdb; pdb.set_trace()

# 运行时进入调试模式
python -m pdb -m src.main migrate --config config.yaml
```

#### 检查数据库状态

```bash
# 查看 SQLite 数据库
sqlite3 data/state/migration.db

# 查询迁移记录
SELECT * FROM migrations;

# 查询文件状态
SELECT file_path, status, error_message FROM files WHERE status = 'FAILED';
```

---

## 📊 性能指标

### 基准测试结果

基于 1000 篇笔记的测试（MacBook Pro M1, 16GB RAM）:

| 指标 | 数值 |
|------|------|
| 平均处理速度 | 2-3 秒/文件 |
| 总耗时 | 40-50 分钟 |
| 成功率 | >95% |
| 图片上传速度 | ~1 秒/图片 |
| 内存占用 | ~200-300 MB |
| API 调用总数 | ~3000-4000 |

### 性能优化建议

#### 1. 调整并发数

```yaml
performance:
  max_concurrent_uploads: 5    # 图片并发上传数
  max_workers: 4               # 线程池大小
```

#### 2. 启用缓存

```yaml
advanced:
  cache_parsed_documents: true
  cache_image_urls: true
```

#### 3. 批量处理

```yaml
migration:
  batch_size: 20              # 每批处理文件数
  batch_delay: 1.0            # 批次间延迟（秒）
```

#### 4. 网络优化

```yaml
rate_limit:
  requests_per_second: 3      # 根据网络情况调整
  timeout: 30                 # 请求超时时间
```

### 大规模迁移建议

对于 5000+ 文件的 vault:

1. **分批迁移**: 使用文件夹过滤，分多次迁移
2. **夜间运行**: 避开 Notion API 高峰期
3. **监控进度**: 使用 `tail -f logs/migration.log`
4. **定期备份**: 迁移前备份 Notion workspace

```yaml
vault:
  path: "/path/to/vault"
  include_patterns:
    - "Projects/**"           # 只迁移 Projects 文件夹
  exclude_patterns:
    - "Archive/**"
    - "Templates/**"
```

---

## 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

### 贡献流程

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 开发规范

- 遵循 PEP 8 代码风格
- 为新功能添加单元测试
- 更新相关文档
- 确保所有测试通过

### 测试要求

```bash
# 运行测试并确保通过
pytest tests/

# 检查代码覆盖率（应 > 70%）
pytest --cov=src --cov-report=term-missing tests/

# 代码格式化
black src/ tests/

# 类型检查
mypy src/
```

---

## 📄 许可证

MIT License - 详见 LICENSE 文件

---

## 🙏 致谢

- [Notion API](https://developers.notion.com/) - 强大的 API 支持
- [notion-sdk-py](https://github.com/ramnes/notion-sdk-py) - Python SDK
- [Obsidian](https://obsidian.md/) - 优秀的笔记工具
- 所有贡献者和测试用户

---

## 📞 支持与联系

### 获取帮助

- **问题反馈**: [GitHub Issues](https://github.com/your-repo/issues)
- **功能请求**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **文档**: 查看 `docs/` 目录获取详细设计文档

### 相关资源

- **Notion API 文档**: https://developers.notion.com/
- **Obsidian 文档**: https://help.obsidian.md/
- **项目文档**:
  - `PROJECT-COMPLETION-REPORT.md` - 项目完成报告
  - `FINAL-TEST-REPORT.md` - 最终测试报告
  - `MAIN-USAGE-GUIDE.md` - 主程序使用指南

---

## 📈 项目状态

| 指标 | 状态 |
|------|------|
| 版本 | 1.0.0 |
| 状态 | ✅ 生产就绪 |
| 测试覆盖率 | 74% |
| 测试通过率 | 100% (244/244) |
| 生产就绪度 | 94/100 |
| 最后更新 | 2026-02-01 |

---

## 🎯 快速链接

- [项目概述](#项目概述) - 了解项目背景和技术栈
- [系统架构](#系统架构) - 查看架构设计和数据流
- [完整目录结构](#完整目录结构) - 浏览项目文件组织
- [核心模块与API](#核心模块与api) - 学习 8 个核心模块的接口
- [安装与配置](#安装与配置) - 快速开始使用
- [使用指南](#使用指南) - CLI 命令和完整流程
- [迁移流程](#迁移流程) - 了解 6 阶段迁移过程
- [测试报告](#测试报告) - 查看测试覆盖率和结果
- [故障排除](#故障排除) - 解决常见问题
- [性能指标](#性能指标) - 了解性能表现和优化建议

---

**🚀 开始迁移你的 Obsidian vault 到 Notion 吧！**

如有任何问题或建议，欢迎提交 Issue 或 Pull Request。

# 剩余模块文档大纲

本文档提供剩余模块的详细设计大纲，可以基于此快速生成完整文档。

---

## 04-MODULE-scanner.md - Vault 扫描器

### 模块概述
- **职责**: 扫描 Obsidian vault，收集所有 Markdown 文件信息
- **输入**: vault_path, include_patterns, exclude_patterns
- **输出**: List[FileMetadata]

### 核心类设计
```python
@dataclass
class FileMetadata:
    path: str
    name: str
    size: int
    modified_at: datetime
    folder: str
    hash: str

class VaultScanner:
    def scan(self, vault_path: str) -> List[FileMetadata]:
        """扫描 vault，返回所有文件元数据"""
        pass

    def _should_include(self, file_path: str) -> bool:
        """检查文件是否应该包含"""
        pass

    def _calculate_hash(self, file_path: str) -> str:
        """计算文件哈希"""
        pass
```

### 关键实现
1. 使用 `os.walk()` 或 `Path.rglob()` 遍历目录
2. 使用 `fnmatch` 或 `pathlib.Path.match()` 匹配模式
3. 计算 MD5 哈希用于变更检测
4. 过滤隐藏文件和排除模式

### 测试用例
- 测试基本扫描
- 测试 include/exclude 模式
- 测试空目录
- 测试符号链接处理

---

## 05-MODULE-parser.md - Markdown 解析器

### 模块概述
- **职责**: 解析 Markdown 文件，提取结构化信息
- **输入**: markdown_content
- **输出**: ParsedContent

### 核心类设计
```python
@dataclass
class WikiLink:
    target: str
    display: Optional[str]
    heading: Optional[str]
    start_pos: int
    end_pos: int

@dataclass
class ParsedContent:
    raw_content: str
    frontmatter: Dict[str, Any]
    wikilinks: List[WikiLink]
    images: List[ImageRef]
    tags: List[str]
    blocks: List[MarkdownBlock]

class MarkdownParser:
    def parse(self, content: str) -> ParsedContent:
        """解析 Markdown 内容"""
        pass

    def extract_frontmatter(self, content: str) -> Tuple[Dict, str]:
        """提取 YAML frontmatter"""
        pass

    def extract_wikilinks(self, content: str) -> List[WikiLink]:
        """提取双向链接"""
        pass

    def extract_images(self, content: str) -> List[ImageRef]:
        """提取图片引用"""
        pass

    def extract_tags(self, content: str) -> List[str]:
        """提取标签"""
        pass
```

### 关键实现
1. 使用 `python-frontmatter` 解析 YAML
2. 使用正则表达式提取 wikilinks: `\[\[([^\]]+)\]\]`
3. 使用正则表达式提取图片: `!\[\[([^\]]+)\]\]` 和 `!\[.*?\]\(([^)]+)\)`
4. 使用正则表达式提取标签: `#([a-zA-Z][a-zA-Z0-9_/-]*)`
5. 使用 `markdown-it-py` 解析 Markdown 结构

### 测试用例
- 测试 frontmatter 解析
- 测试 wikilink 提取（含别名、标题链接）
- 测试图片提取
- 测试标签提取
- 测试复杂嵌套结构

---

## 06-MODULE-converter.md - Notion 转换器

### 模块概述
- **职责**: 将 Markdown 转换为 Notion blocks
- **输入**: ParsedContent, page_id_map, upload_map
- **输出**: List[NotionBlock]

### 核心类设计
```python
class NotionConverter:
    def convert(
        self,
        parsed: ParsedContent,
        page_id_map: Dict[str, str],
        upload_map: Dict[str, str]
    ) -> List[NotionBlock]:
        """转换为 Notion blocks"""
        pass

    def _convert_heading(self, token) -> Dict:
        """转换标题"""
        pass

    def _convert_paragraph(self, token) -> Dict:
        """转换段落"""
        pass

    def _convert_list(self, token) -> List[Dict]:
        """转换列表"""
        pass

    def _convert_code_block(self, token) -> Dict:
        """转换代码块"""
        pass

    def _convert_table(self, token) -> List[Dict]:
        """转换表格"""
        pass

    def _replace_wikilinks(
        self,
        content: str,
        page_id_map: Dict[str, str]
    ) -> str:
        """替换 wikilinks 为 Notion 链接"""
        pass

    def _build_rich_text(self, text: str) -> List[Dict]:
        """构建 rich_text 对象"""
        pass
```

### 关键实现
1. 使用 `markdown-it-py` 解析 Markdown 为 tokens
2. 遍历 tokens，转换为对应的 Notion block 类型
3. 处理行内格式（粗体、斜体、代码）
4. 替换 wikilinks 为 Notion 页面 URL
5. 替换图片引用为 upload_id
6. 处理嵌套列表（递归）

### Markdown → Notion 映射
- `# Heading` → `heading_1`
- `## Heading` → `heading_2`
- `- Item` → `bulleted_list_item`
- `1. Item` → `numbered_list_item`
- `- [ ] Task` → `to_do` (unchecked)
- ` ```code``` ` → `code`
- `> Quote` → `quote`
- `---` → `divider`
- `![](img)` → `image`

### 测试用例
- 测试各种 Markdown 元素转换
- 测试 wikilink 替换
- 测试图片替换
- 测试嵌套列表
- 测试行内格式

---

## 08-MODULE-notion-client.md - Notion 客户端

### 模块概述
- **职责**: 封装 Notion API 调用，处理速率限制和错误
- **输入**: API 请求参数
- **输出**: API 响应

### 核心类设计
```python
class RateLimiter:
    def __init__(self, max_rps: int = 3):
        self.max_rps = max_rps
        self.requests = deque()

    def acquire(self):
        """获取请求许可（阻塞直到可以发送）"""
        pass

class NotionClient:
    def __init__(self, token: str, rate_limiter: RateLimiter):
        self.client = Client(auth=token)
        self.rate_limiter = rate_limiter

    def create_page(
        self,
        title: str,
        parent_id: str,
        properties: Optional[Dict] = None
    ) -> str:
        """创建页面，返回 page_id"""
        pass

    def append_blocks(
        self,
        page_id: str,
        blocks: List[Dict]
    ) -> None:
        """添加 blocks 到页面"""
        pass

    def get_page(self, page_id: str) -> Dict:
        """获取页面信息"""
        pass

    def delete_page(self, page_id: str) -> None:
        """删除页面"""
        pass

    def _api_call_with_retry(
        self,
        func,
        *args,
        max_retries: int = 3,
        **kwargs
    ):
        """带重试的 API 调用"""
        pass
```

### 关键实现
1. 使用 `notion-client` SDK
2. 实现速率限制器（令牌桶或滑动窗口）
3. 实现重试机制（指数退避）
4. 处理 429 错误（速率限制）
5. 处理其他 API 错误
6. 记录 API 调用日志

### 测试用例
- 测试速率限制
- 测试重试机制
- 测试错误处理
- 测试 API 调用（使用 Mock）

---

## 09-MODULE-state-manager.md - 状态管理器

### 模块概述
- **职责**: 持久化迁移状态，支持断点续传
- **输入**: 迁移事件
- **输出**: 状态查询结果

### 核心类设计
```python
class StateManager:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        self._init_database()

    def create_migration(
        self,
        vault_path: str,
        notion_parent_id: str
    ) -> int:
        """创建新的迁移记录，返回 migration_id"""
        pass

    def save_file_metadata(
        self,
        migration_id: int,
        file_metadata: FileMetadata
    ) -> None:
        """保存文件元数据"""
        pass

    def mark_file_completed(
        self,
        file_path: str,
        page_id: str
    ) -> None:
        """标记文件完成"""
        pass

    def mark_file_failed(
        self,
        file_path: str,
        error: str
    ) -> None:
        """标记文件失败"""
        pass

    def get_pending_files(
        self,
        migration_id: int
    ) -> List[str]:
        """获取待处理文件"""
        pass

    def get_migration_stats(
        self,
        migration_id: int
    ) -> Dict:
        """获取迁移统计"""
        pass

    def checkpoint(self) -> None:
        """保存检查点"""
        pass
```

### 数据库 Schema
```sql
CREATE TABLE migrations (...);
CREATE TABLE files (...);
CREATE TABLE images (...);
CREATE TABLE links (...);
```

### 关键实现
1. 使用 SQLite 存储状态
2. 实现事务支持
3. 定期 checkpoint
4. 提供查询接口
5. 支持迁移恢复

### 测试用例
- 测试创建迁移
- 测试保存状态
- 测试查询状态
- 测试恢复迁移

---

## 11-ERROR-HANDLING.md - 错误处理策略

### 错误分类
1. **可恢复错误** (Recoverable)
   - 网络超时
   - 速率限制 (429)
   - 临时 API 错误 (5xx)
   - **策略**: 重试（指数退避）

2. **不可恢复错误** (Non-recoverable)
   - 认证失败 (401)
   - 权限不足 (403)
   - 文件不存在
   - 格式错误
   - **策略**: 记录错误，跳过，继续

3. **致命错误** (Fatal)
   - 配置错误
   - 数据库损坏
   - 磁盘空间不足
   - **策略**: 停止迁移，报告

### 错误处理流程
```python
def process_with_error_handling(item):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            return process(item)
        except RecoverableError as e:
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                time.sleep(wait)
            else:
                raise
        except NonRecoverableError as e:
            logger.error(f"Skipping {item}: {e}")
            return None
        except FatalError as e:
            logger.critical(f"Fatal: {e}")
            sys.exit(1)
```

### 日志记录
- DEBUG: 详细调试信息
- INFO: 正常流程信息
- WARNING: 警告（可恢复）
- ERROR: 错误（文件失败）
- CRITICAL: 致命错误

---

## 12-TESTING-STRATEGY.md - 测试策略

### 测试层级

#### 1. 单元测试
- 每个模块独立测试
- 使用 Mock 隔离依赖
- 覆盖率目标: >80%

#### 2. 集成测试
- 测试模块间交互
- 使用真实 API（测试环境）
- 测试完整流程

#### 3. 端到端测试
- 测试完整迁移流程
- 使用测试 vault
- 验证结果正确性

### 测试工具
- `pytest`: 测试框架
- `pytest-cov`: 覆盖率
- `pytest-mock`: Mock 支持
- `unittest.mock`: Mock 对象

### 测试数据
创建测试 vault:
```
test_vault/
├── note1.md (基础 Markdown)
├── note2.md (含 wikilinks)
├── note3.md (含图片)
├── note4.md (含代码块)
├── note5.md (含表格)
├── note6.md (含任务列表)
└── Attachments/
    ├── image1.png
    └── image2.jpg
```

### CI/CD
```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
      - run: pip install -r requirements.txt
      - run: pytest --cov=src tests/
```

---

## 📝 文档生成建议

基于以上大纲，可以快速生成完整文档：

1. **复制模板**: 使用 07-MODULE-image-uploader.md 作为模板
2. **替换内容**: 根据上述大纲填充具体内容
3. **添加示例**: 为每个方法添加代码示例
4. **完善测试**: 添加完整的测试用例

每个文档预计 15-20KB，总计约 100KB。

---

**创建日期**: 2026-01-31
**状态**: 大纲完成，待详细展开

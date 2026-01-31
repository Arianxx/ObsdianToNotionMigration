# 12 - 测试策略 (Testing Strategy)

## 📋 测试层级

### 1. 单元测试 (Unit Tests)

**目标**: 测试单个函数/方法的正确性
**覆盖率目标**: >80%

```python
# tests/unit/test_config_manager.py
import pytest
from config.config_manager import ConfigManager

class TestConfigManager:
    def test_load_valid_config(self, temp_config_file):
        """测试加载有效配置"""
        config = ConfigManager.load(temp_config_file)
        assert config.notion.token == "secret_test"

    def test_validation_missing_token(self):
        """测试缺少必填字段"""
        config = Config(notion=NotionConfig(token="", parent_page_id="test"))
        errors = config.validate()
        assert len(errors) > 0

# tests/unit/test_vault_scanner.py
class TestVaultScanner:
    def test_scan_basic(self, temp_vault):
        """测试基本扫描"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)
        assert len(files) > 0

    def test_exclude_patterns(self, temp_vault):
        """测试排除模式"""
        scanner = VaultScanner(exclude_patterns=[".obsidian/**"])
        files = scanner.scan(temp_vault)
        assert all(".obsidian" not in f.path for f in files)
```

---

### 2. 集成测试 (Integration Tests)

**目标**: 测试模块间交互
**工具**: pytest + Mock

```python
# tests/integration/test_migration_flow.py
import pytest
from unittest.mock import Mock, patch

class TestMigrationFlow:
    @pytest.fixture
    def mock_notion_client(self):
        """Mock Notion 客户端"""
        client = Mock()
        client.create_page.return_value = {"id": "mock-page-id"}
        return client

    def test_scan_and_parse(self, temp_vault):
        """测试扫描和解析流程"""
        # 扫描
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        # 解析
        parser = MarkdownParser()
        for file in files:
            with open(file.path) as f:
                parsed = parser.parse(f.read())
                assert parsed is not None

    def test_parse_and_convert(self):
        """测试解析和转换流程"""
        # 解析
        parser = MarkdownParser()
        content = "# Heading\n\nParagraph with [[link]]"
        parsed = parser.parse(content)

        # 转换
        converter = NotionConverter()
        blocks = converter.convert(parsed, {}, {})
        assert len(blocks) > 0

    def test_upload_and_create_page(self, mock_notion_client, temp_image):
        """测试上传和创建页面流程"""
        # 上传图片
        uploader = ImageUploader(mock_notion_client, "/tmp")
        upload_id = uploader.upload_image(temp_image)

        # 创建页面
        page_id = mock_notion_client.create_page(
            title="Test",
            parent_id="parent-id"
        )

        assert upload_id is not None
        assert page_id == "mock-page-id"
```

---

### 3. 端到端测试 (E2E Tests)

**目标**: 测试完整迁移流程
**环境**: 测试 Notion workspace

```python
# tests/e2e/test_full_migration.py
import pytest

@pytest.mark.e2e
@pytest.mark.slow
class TestFullMigration:
    @pytest.fixture
    def test_vault(self, tmp_path):
        """创建测试 vault"""
        vault = tmp_path / "test_vault"
        vault.mkdir()

        # 创建测试笔记
        (vault / "note1.md").write_text("# Note 1\n\nContent")
        (vault / "note2.md").write_text("# Note 2\n\nLink to [[note1]]")

        # 创建图片
        images = vault / "Attachments"
        images.mkdir()
        (images / "test.png").write_bytes(b"fake image data")

        return str(vault)

    def test_complete_migration(self, test_vault, notion_token, parent_page_id):
        """测试完整迁移流程"""
        # 配置
        config = Config(
            notion=NotionConfig(token=notion_token, parent_page_id=parent_page_id),
            vault=VaultConfig(path=test_vault)
        )

        # 创建编排器
        orchestrator = MigrationOrchestrator(config, ...)

        # 执行迁移
        report = orchestrator.run_migration()

        # 验证结果
        assert report.successful_files == 2
        assert report.failed_files == 0
        assert report.uploaded_images == 1

        # 验证 Notion 页面
        # TODO: 实际验证 Notion 中的页面
```

---

## 🧪 测试工具和框架

### pytest 配置

```python
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*

markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    slow: Slow tests

addopts =
    -v
    --strict-markers
    --cov=src
    --cov-report=html
    --cov-report=term-missing
```

### conftest.py

```python
# tests/conftest.py
import pytest
import tempfile
from pathlib import Path

@pytest.fixture
def temp_vault():
    """创建临时 vault"""
    with tempfile.TemporaryDirectory() as tmpdir:
        vault = Path(tmpdir)

        # 创建测试文件
        (vault / "note1.md").write_text("# Note 1")
        (vault / "note2.md").write_text("# Note 2\n\n[[note1]]")

        # 创建子文件夹
        (vault / "folder").mkdir()
        (vault / "folder" / "note3.md").write_text("# Note 3")

        # 创建图片
        (vault / "Attachments").mkdir()
        (vault / "Attachments" / "test.png").write_bytes(b"PNG")

        yield str(vault)

@pytest.fixture
def temp_config_file():
    """创建临时配置文件"""
    config_content = """
notion:
  token: secret_test
  parent_page_id: test-page-id
vault:
  path: /tmp/test_vault
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(config_content)
        yield f.name
    os.unlink(f.name)

@pytest.fixture
def mock_notion_client():
    """Mock Notion 客户端"""
    from unittest.mock import Mock
    client = Mock()
    client.create_page.return_value = {"id": "mock-page-id"}
    client.append_blocks.return_value = None
    return client
```

---

## 📊 测试覆盖率

### 覆盖率目标

| 模块 | 目标覆盖率 | 优先级 |
|------|-----------|--------|
| ConfigManager | >90% | 高 |
| VaultScanner | >85% | 高 |
| MarkdownParser | >85% | 高 |
| NotionConverter | >80% | 高 |
| ImageUploader | >80% | 中 |
| NotionClient | >75% | 中 |
| StateManager | >80% | 中 |
| Orchestrator | >70% | 低 |

### 运行覆盖率测试

```bash
# 运行所有测试并生成覆盖率报告
pytest --cov=src --cov-report=html

# 查看报告
open htmlcov/index.html

# 只运行单元测试
pytest -m unit

# 只运行集成测试
pytest -m integration

# 跳过慢速测试
pytest -m "not slow"
```

---

## 🔍 测试数据

### 测试 Vault 结构

```
test_vault/
├── basic/
│   ├── note1.md              # 基础 Markdown
│   ├── note2.md              # 含 wikilinks
│   └── note3.md              # 含图片
├── advanced/
│   ├── code_blocks.md        # 代码块
│   ├── tables.md             # 表格
│   ├── tasks.md              # 任务列表
│   └── nested_lists.md       # 嵌套列表
├── edge_cases/
│   ├── empty.md              # 空文件
│   ├── large.md              # 大文件 (>1MB)
│   ├── special_chars.md      # 特殊字符
│   └── broken_links.md       # 断链
└── Attachments/
    ├── image1.png
    ├── image2.jpg
    └── large_image.png       # >20MB
```

### 测试用例示例

```python
# tests/fixtures/test_notes.py

BASIC_NOTE = """# Basic Note

This is a basic note with **bold** and *italic* text.

- List item 1
- List item 2
"""

NOTE_WITH_WIKILINKS = """# Note with Links

Link to [[Other Note]] and [[Another Note|Alias]].

Also link to [[Note#Heading]].
"""

NOTE_WITH_IMAGES = """# Note with Images

Wikilink image: ![[image.png]]

Markdown image: ![Alt text](path/to/image.jpg)
"""

NOTE_WITH_CODE = """# Note with Code

Inline `code` and block:

```python
def hello():
    print("Hello, World!")
```
"""

NOTE_WITH_TASKS = """# Tasks

- [ ] Todo 1
- [x] Done 1
- [ ] Todo 2
"""
```

---

## 🚀 CI/CD 集成

### GitHub Actions

```yaml
# .github/workflows/test.yml
name: Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest

    strategy:
      matrix:
        python-version: [3.9, 3.10, 3.11]

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install -r requirements-dev.txt

    - name: Run linters
      run: |
        black --check src/
        flake8 src/
        mypy src/

    - name: Run unit tests
      run: |
        pytest -m unit --cov=src --cov-report=xml

    - name: Run integration tests
      run: |
        pytest -m integration

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
```

---

## 📝 测试最佳实践

### 1. 测试命名

```python
# 好的命名
def test_scan_returns_all_markdown_files():
    pass

def test_parse_extracts_wikilinks_correctly():
    pass

def test_upload_fails_when_file_too_large():
    pass

# 不好的命名
def test1():
    pass

def test_stuff():
    pass
```

### 2. 测试隔离

```python
# 每个测试独立
def test_a():
    scanner = VaultScanner()  # 新实例
    # ...

def test_b():
    scanner = VaultScanner()  # 新实例
    # ...
```

### 3. 使用 Fixtures

```python
@pytest.fixture
def scanner():
    """共享的 scanner fixture"""
    return VaultScanner()

def test_with_fixture(scanner):
    files = scanner.scan("/tmp")
    assert len(files) >= 0
```

### 4. 参数化测试

```python
@pytest.mark.parametrize("pattern,expected", [
    ("*.md", True),
    ("**/*.md", True),
    (".obsidian/**", False),
])
def test_pattern_matching(pattern, expected):
    result = match_pattern("note.md", pattern)
    assert result == expected
```

---

## 🎯 测试检查清单

### 提交前检查

- [ ] 所有单元测试通过
- [ ] 代码覆盖率 >80%
- [ ] 代码格式化 (black)
- [ ] 代码检查通过 (flake8)
- [ ] 类型检查通过 (mypy)
- [ ] 文档已更新

### PR 检查

- [ ] 所有测试通过
- [ ] 集成测试通过
- [ ] 代码审查完成
- [ ] 无明显性能问题
- [ ] 错误处理完善

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31
**状态**: 完整测试策略

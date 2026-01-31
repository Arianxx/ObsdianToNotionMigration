# Contributing to Obsidian to Notion Migration Tool

感谢你考虑为本项目做出贡献！

## 行为准则

请遵循友好、尊重和包容的原则与社区成员互动。

## 如何贡献

### 报告 Bug

如果你发现了 bug，请创建一个 issue 并包含以下信息：

- **清晰的标题**：简要描述问题
- **详细描述**：问题的详细说明
- **复现步骤**：如何重现该问题
- **预期行为**：你期望发生什么
- **实际行为**：实际发生了什么
- **环境信息**：
  - Python 版本
  - 操作系统
  - 依赖版本
- **日志输出**：相关的错误日志
- **配置文件**：你的 config.yaml（隐藏敏感信息）

### 提出新功能

如果你有新功能的想法：

1. 先检查 [Issues](https://github.com/your-repo/issues) 是否已有类似建议
2. 创建一个 Feature Request issue
3. 详细描述功能的用途和实现思路
4. 说明为什么这个功能对用户有价值

### 提交代码

#### 开发流程

1. **Fork 仓库**
   ```bash
   # 在 GitHub 上 fork 本仓库
   git clone https://github.com/your-username/obsidian-to-notion-migration.git
   cd obsidian-to-notion-migration
   ```

2. **创建分支**
   ```bash
   git checkout -b feature/your-feature-name
   # 或
   git checkout -b fix/your-bug-fix
   ```

3. **设置开发环境**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   pip install -r requirements-dev.txt  # 如果有开发依赖
   ```

4. **编写代码**
   - 遵循 PEP 8 代码风格
   - 添加必要的注释和文档字符串
   - 保持代码简洁和可读

5. **编写测试**
   ```bash
   # 为新功能添加测试
   # 测试文件放在 tests/unit/ 或 tests/integration/

   # 运行测试
   pytest tests/

   # 检查覆盖率
   pytest --cov=src --cov-report=term-missing tests/
   ```

6. **代码质量检查**
   ```bash
   # 格式化代码
   black src/ tests/

   # 检查代码风格
   flake8 src/ tests/

   # 类型检查
   mypy src/
   ```

7. **提交更改**
   ```bash
   git add .
   git commit -m "feat: add new feature description"
   # 或
   git commit -m "fix: fix bug description"
   ```

   **提交信息格式**：
   - `feat:` 新功能
   - `fix:` Bug 修复
   - `docs:` 文档更新
   - `style:` 代码格式（不影响功能）
   - `refactor:` 重构
   - `test:` 测试相关
   - `chore:` 构建/工具相关

8. **推送到 GitHub**
   ```bash
   git push origin feature/your-feature-name
   ```

9. **创建 Pull Request**
   - 在 GitHub 上创建 PR
   - 填写 PR 模板
   - 链接相关的 issue
   - 等待代码审查

#### Pull Request 要求

- ✅ 所有测试通过
- ✅ 代码覆盖率不降低（保持 > 70%）
- ✅ 代码风格检查通过
- ✅ 更新相关文档
- ✅ 添加必要的测试
- ✅ 提交信息清晰明确
- ✅ 没有合并冲突

### 代码规范

#### Python 代码风格

```python
# 使用 type hints
def process_file(file_path: str, config: Config) -> ParsedDocument:
    """
    处理单个文件

    Args:
        file_path: 文件路径
        config: 配置对象

    Returns:
        解析后的文档对象

    Raises:
        FileNotFoundError: 文件不存在
        ParseError: 解析失败
    """
    pass

# 使用有意义的变量名
vault_files = scanner.scan(vault_path)  # Good
files = scanner.scan(path)              # Bad

# 保持函数简短（< 50 行）
# 单一职责原则
```

#### 测试规范

```python
import pytest
from src.parser.markdown_parser import MarkdownParser

class TestMarkdownParser:
    """MarkdownParser 测试类"""

    @pytest.fixture
    def parser(self):
        """创建 parser 实例"""
        return MarkdownParser()

    def test_extract_wikilinks(self, parser):
        """测试提取 wikilinks"""
        content = "Link to [[Note 1]] and [[Note 2]]"
        links = parser.extract_wikilinks(content)

        assert len(links) == 2
        assert "Note 1" in links
        assert "Note 2" in links

    def test_extract_wikilinks_empty(self, parser):
        """测试空内容"""
        content = "No links here"
        links = parser.extract_wikilinks(content)

        assert len(links) == 0
```

### 文档规范

- 所有公共 API 必须有文档字符串
- 使用中文编写文档
- 包含参数说明、返回值、异常
- 提供使用示例

### 审查流程

1. 提交 PR 后，维护者会进行代码审查
2. 可能会要求修改
3. 所有讨论解决后，PR 会被合并
4. 你的贡献会被记录在 CHANGELOG.md 中

## 开发资源

- **架构文档**: `docs/architecture/`
- **模块文档**: `docs/modules/`
- **测试策略**: `docs/architecture/12-TESTING-STRATEGY.md`
- **API 文档**: 查看各模块的 docstring

## 获取帮助

- 💬 [GitHub Discussions](https://github.com/your-repo/discussions)
- 🐛 [GitHub Issues](https://github.com/your-repo/issues)
- 📧 Email: your-email@example.com

## 致谢

感谢所有贡献者！你们的贡献让这个项目变得更好。

---

再次感谢你的贡献！🎉

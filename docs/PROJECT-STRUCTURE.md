# 项目目录结构

本文档详细说明了项目的目录组织结构。

## 📁 完整目录树

```
obsidian-to-notion-migration/
│
├── 📄 README.md                      # 项目主文档（中文，1334 行）
├── 📄 LICENSE                        # MIT 开源协议
├── 📄 CHANGELOG.md                   # 版本更新日志
├── 📄 CONTRIBUTING.md                # 贡献指南
├── 📄 .gitignore                     # Git 忽略文件配置
├── 📄 .env.example                   # 环境变量示例
├── 📄 config.example.yaml            # 配置文件示例
├── 📄 requirements.txt               # Python 依赖清单
├── 📄 requirements-core.txt          # 核心依赖清单
├── 📄 pytest.ini                     # pytest 配置
├── 📄 .coveragerc                    # 测试覆盖率配置
├── 📄 coverage.xml                   # 覆盖率报告（XML）
├── 📄 migration_report.json          # 迁移报告（运行时生成）
│
├── 📂 src/                           # 源代码目录
│   ├── 📄 __init__.py
│   ├── 📄 main.py                    # CLI 入口点（505 行）
│   │
│   ├── 📂 config/                    # 配置管理模块
│   │   ├── 📄 __init__.py
│   │   └── 📄 manager.py             # ConfigManager 类
│   │
│   ├── 📂 scanner/                   # Vault 扫描模块
│   │   ├── 📄 __init__.py
│   │   └── 📄 vault_scanner.py       # VaultScanner 类
│   │
│   ├── 📂 parser/                    # Markdown 解析模块
│   │   ├── 📄 __init__.py
│   │   └── 📄 markdown_parser.py     # MarkdownParser 类
│   │
│   ├── 📂 converter/                 # Notion 转换模块
│   │   ├── 📄 __init__.py
│   │   └── 📄 notion_converter.py    # NotionConverter 类
│   │
│   ├── 📂 image_uploader/            # 图片上传模块
│   │   ├── 📄 __init__.py
│   │   └── 📄 uploader.py            # ImageUploader 类
│   │
│   ├── 📂 notion_client/             # Notion API 客户端
│   │   ├── 📄 __init__.py
│   │   └── 📄 client.py              # NotionClient 类
│   │
│   ├── 📂 state/                     # 状态管理模块
│   │   ├── 📄 __init__.py
│   │   └── 📄 manager.py             # StateManager 类
│   │
│   └── 📂 orchestrator/              # 编排器模块
│       ├── 📄 __init__.py
│       └── 📄 orchestrator.py        # MigrationOrchestrator 类
│
├── 📂 tests/                         # 测试目录
│   ├── 📄 __init__.py
│   ├── 📄 conftest.py                # pytest fixtures 和配置
│   │
│   ├── 📂 unit/                      # 单元测试（244 tests）
│   │   ├── 📄 __init__.py
│   │   ├── 📄 test_config.py         # ConfigManager 测试
│   │   ├── 📄 test_scanner.py        # VaultScanner 测试
│   │   ├── 📄 test_parser.py         # MarkdownParser 测试
│   │   ├── 📄 test_converter.py      # NotionConverter 测试
│   │   ├── 📄 test_image_uploader.py # ImageUploader 测试
│   │   ├── 📄 test_notion_client.py  # NotionClient 测试
│   │   ├── 📄 test_state_manager.py  # StateManager 测试
│   │   └── 📄 test_orchestrator.py   # Orchestrator 测试
│   │
│   ├── 📂 integration/               # 集成测试
│   │   ├── 📄 __init__.py
│   │   └── 📄 test_migration_flow.py # 端到端流程测试
│   │
│   ├── 📂 e2e/                       # E2E 测试目录（预留）
│   └── 📂 fixtures/                  # 测试数据和 fixtures
│
├── 📂 docs/                          # 文档目录
│   ├── 📄 README.md                  # 文档索引
│   ├── 📄 INDEX.md                   # 文档总索引
│   │
│   ├── 📂 architecture/              # 架构文档（5 篇）
│   │   ├── 📄 00-PROJECT-OVERVIEW.md
│   │   ├── 📄 01-ARCHITECTURE.md
│   │   ├── 📄 02-API-DEPENDENCIES.md
│   │   ├── 📄 11-ERROR-HANDLING.md
│   │   └── 📄 12-TESTING-STRATEGY.md
│   │
│   ├── 📂 modules/                   # 模块文档（5 篇，覆盖 8 模块）
│   │   ├── 📄 03-MODULE-config.md
│   │   ├── 📄 04-MODULE-scanner.md
│   │   ├── 📄 05-06-08-09-MODULES.md
│   │   ├── 📄 07-MODULE-image-uploader.md
│   │   └── 📄 10-MODULE-orchestrator.md
│   │
│   ├── 📂 reports/                   # 报告文档（8 篇）
│   │   ├── 📄 PROJECT-COMPLETION-REPORT.md
│   │   ├── 📄 FINAL-TEST-REPORT.md
│   │   ├── 📄 COVERAGE-IMPROVEMENT-REPORT.md
│   │   ├── 📄 IMPLEMENTATION-COMPLETE.md
│   │   ├── 📄 TEST-REPORT-FINAL.md
│   │   ├── 📄 TEST-REPORT.md
│   │   ├── 📄 COMPLETION-REPORT-FINAL.md
│   │   └── 📄 COMPLETION-REPORT.md
│   │
│   └── 📂 guides/                    # 使用指南（4 篇）
│       ├── 📄 MAIN-USAGE-GUIDE.md
│       ├── 📄 MAIN-PY-IMPLEMENTATION-SUMMARY.md
│       ├── 📄 PROJECT-SUMMARY.md
│       └── 📄 REMAINING-MODULES-OUTLINE.md
│
├── 📂 examples/                      # 示例文件
│   └── 📄 config.example.yaml        # 配置文件示例
│
├── 📂 scripts/                       # 实用脚本
│   └── 📄 quickstart.py              # 快速开始脚本
│
├── 📂 data/                          # 数据目录
│   └── 📂 state/                     # SQLite 数据库存储
│       └── 📄 migration.db           # 迁移状态数据库（运行时生成）
│
├── 📂 logs/                          # 日志目录
│   └── 📄 migration.log              # 迁移日志（运行时生成）
│
├── 📂 htmlcov/                       # 测试覆盖率报告（HTML）
│   └── 📄 index.html                 # 覆盖率报告首页
│
└── 📂 .github/                       # GitHub 配置（预留）
    ├── 📂 workflows/                 # GitHub Actions
    ├── 📄 ISSUE_TEMPLATE.md          # Issue 模板
    └── 📄 PULL_REQUEST_TEMPLATE.md   # PR 模板

```

## 📊 目录统计

### 源代码
- **模块数量**: 8 个核心模块
- **代码文件**: ~20 个 Python 文件
- **代码行数**: ~3000+ 行

### 测试
- **测试文件**: 9 个
- **测试用例**: 244 个
- **测试覆盖率**: 74% 整体，核心模块 85%+

### 文档
- **文档总数**: 25+ 篇
- **架构文档**: 5 篇
- **模块文档**: 5 篇
- **报告文档**: 8 篇
- **使用指南**: 4 篇
- **主文档**: README.md (1334 行)

## 🎯 目录说明

### 核心目录

#### `src/` - 源代码
所有生产代码，按模块组织，每个模块一个子目录。

#### `tests/` - 测试代码
- `unit/` - 单元测试，每个模块对应一个测试文件
- `integration/` - 集成测试
- `e2e/` - 端到端测试（预留）
- `fixtures/` - 测试数据

#### `docs/` - 文档
- `architecture/` - 架构和设计文档
- `modules/` - 各模块详细文档
- `reports/` - 项目报告
- `guides/` - 使用指南

### 配置文件

#### 根目录配置
- `.gitignore` - Git 忽略规则
- `.env.example` - 环境变量模板
- `config.example.yaml` - 配置文件模板
- `pytest.ini` - pytest 配置
- `.coveragerc` - 覆盖率配置

### 运行时目录

#### `data/` - 数据存储
运行时生成的数据库文件。

#### `logs/` - 日志文件
运行时生成的日志。

#### `htmlcov/` - 覆盖率报告
运行测试后生成的 HTML 覆盖率报告。

## 🔧 目录使用

### 开发者
```bash
# 查看源代码
cd src/

# 运行测试
pytest tests/

# 查看文档
cd docs/
```

### 用户
```bash
# 查看主文档
cat README.md

# 复制配置示例
cp config.example.yaml config.yaml

# 运行快速开始脚本
python scripts/quickstart.py
```

### 贡献者
```bash
# 查看贡献指南
cat CONTRIBUTING.md

# 查看更新日志
cat CHANGELOG.md

# 运行测试
pytest --cov=src tests/
```

## 📝 文件命名规范

### Python 文件
- 模块文件: `module_name.py`
- 测试文件: `test_module_name.py`
- 使用小写和下划线

### 文档文件
- Markdown 格式: `.md`
- 大写命名: `README.md`, `CHANGELOG.md`
- 编号前缀: `01-ARCHITECTURE.md`

### 配置文件
- YAML 格式: `.yaml`
- 示例文件: `.example` 后缀

## 🎨 目录设计原则

1. **模块化**: 每个功能模块独立目录
2. **分层清晰**: 源码、测试、文档分离
3. **易于导航**: 清晰的目录结构和命名
4. **专业规范**: 遵循 Python 项目最佳实践
5. **文档完善**: 每个目录都有说明文档

---

**提示**: 这个目录结构遵循 Python 项目的最佳实践，便于开发、测试和维护。

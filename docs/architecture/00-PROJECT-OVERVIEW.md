# Obsidian to Notion Migration Tool - 项目总览

## 📋 项目信息

**项目名称**: Obsidian to Notion Migration Tool
**版本**: 1.0.0
**创建日期**: 2026-01-31
**目标**: 将 Obsidian 笔记库完整迁移到 Notion，保留格式、链接和图片

---

## 🎯 项目目标

### 核心目标
1. **完整迁移** 100-1000 篇 Obsidian 笔记到 Notion
2. **保留结构** 维持文件夹层级和笔记组织
3. **转换链接** 将 Obsidian 双向链接 `[[note]]` 转换为 Notion 页面链接
4. **上传图片** 将本地图片上传到 Notion，保持引用完整
5. **格式保真** 尽可能保留 Markdown 格式（标题、列表、代码块、表格等）

### 非功能性目标
- **可靠性**: 支持断点续传，失败后可恢复
- **性能**: 合理利用并发，控制在 Notion API 速率限制内
- **可观测性**: 详细日志、进度跟踪、迁移报告
- **可测试性**: 模块化设计，单元测试覆盖
- **可维护性**: 清晰的代码结构，完善的文档

---

## 📊 需求分析

### 源数据特征（基于实际 Vault 分析）

**Vault 路径**: `/Users/arianx/Library/Mobile Documents/iCloud~md~obsidian/Documents/iCloud Note`

**内容类型**:
- ✅ 日记笔记（2016-2026+）
- ✅ 阅读笔记（书籍摘录）
- ✅ 技术文档（Rust 编程笔记）
- ✅ 代码块（带语言标识）
- ✅ 图片嵌入 `![[image.png]]`
- ✅ 双向链接 `[[Note Name]]`
- ✅ 引用块
- ✅ 表格（Purchase Record.md）
- ✅ 任务列表 `- [ ]` / `- [x]`（计划.md, Read List.md）
- ✅ 水平分隔线 `---`
- ✅ 中英文混合内容

**图片存储**:
- 主要位置: `./Attachments/` 文件夹
- 多个附件文件夹分布在不同目录
- 格式: PNG, JPEG, JPG
- 可能包含 HEIC（iPhone 照片）

**链接模式**:
- Wikilink 格式: `[[Note Name]]`
- 可能包含别名: `[[Note|Display Text]]`
- 可能包含标题链接: `[[Note#Heading]]`

**标签使用**:
- 内联标签: `#tag`（使用较少）
- YAML frontmatter 标签（使用较少）

---

## 🏗️ 系统架构概览

### 架构原则
1. **模块化**: 每个功能独立模块，低耦合高内聚
2. **可测试**: 接口清晰，便于单元测试和集成测试
3. **可扩展**: 易于添加新的 Markdown 语法支持
4. **容错性**: 单个文件失败不影响整体迁移
5. **可恢复**: 使用数据库记录状态，支持断点续传

### 核心模块

```
┌─────────────────────────────────────────────────────────────┐
│                     Main Orchestrator                        │
│                    (主编排器 - 协调所有模块)                   │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌──────────────┐      ┌──────────────┐     ┌──────────────┐
│ Config       │      │ State        │     │ Progress     │
│ Manager      │      │ Manager      │     │ Tracker      │
└──────────────┘      └──────────────┘     └──────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌──────────────┐      ┌──────────────┐     ┌──────────────┐
│ Vault        │      │ Markdown     │     │ Notion       │
│ Scanner      │      │ Parser       │     │ Converter    │
└──────────────┘      └──────────────┘     └──────────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              ▼
                      ┌──────────────┐
                      │ Image        │
                      │ Uploader     │
                      └──────────────┘
                              │
                              ▼
                      ┌──────────────┐
                      │ Notion       │
                      │ Client       │
                      └──────────────┘
```

### 数据流

```
Phase 1: SCAN & ANALYZE
  Vault Scanner → State Manager
  - 扫描所有 .md 文件
  - 提取元数据（路径、大小、修改时间）
  - 保存到状态数据库

Phase 2: PARSE & EXTRACT
  Markdown Parser → State Manager
  - 解析每个文件的内容
  - 提取双向链接、图片引用、标签
  - 构建依赖图

Phase 3: UPLOAD IMAGES
  Image Uploader → Notion Client → State Manager
  - 上传所有图片到 Notion
  - 记录 upload_id 映射
  - 处理格式转换和压缩

Phase 4: CREATE PAGES
  Notion Client → State Manager
  - 按依赖顺序创建页面
  - 先创建被引用的页面
  - 记录 page_id 映射

Phase 5: POPULATE CONTENT
  Notion Converter → Notion Client → State Manager
  - 转换 Markdown 为 Notion blocks
  - 替换链接和图片引用
  - 批量添加内容（100 blocks/request）

Phase 6: VERIFY & REPORT
  - 验证所有页面创建成功
  - 检查链接完整性
  - 生成迁移报告
```

---

## 🔧 技术栈

### 编程语言
- **Python 3.9+**

### 核心依赖
```python
notion-client==2.2.1      # Notion 官方 SDK
python-dotenv==1.0.0      # 环境变量管理
pyyaml==6.0.1             # YAML 配置解析
pillow==10.2.0            # 图片处理
markdown-it-py==3.0.0     # Markdown 解析
tqdm==4.66.1              # 进度条
click==8.1.7              # CLI 框架
requests==2.31.0          # HTTP 请求
```

### 可选依赖
```python
pillow-heif==0.15.0       # HEIC 图片支持
pypandoc==1.12            # 高级 Markdown 解析
beautifulsoup4==4.12.3    # HTML 解析
```

### 开发依赖
```python
pytest==8.0.0             # 测试框架
pytest-cov==4.1.0         # 测试覆盖率
black==24.1.1             # 代码格式化
flake8==7.0.0             # 代码检查
mypy==1.8.0               # 类型检查
```

### 数据存储
- **SQLite 3**: 状态管理和迁移进度跟踪

---

## 📁 项目结构

```
obsidian-to-notion-migration/
├── README.md                    # 项目说明
├── requirements.txt             # Python 依赖
├── setup.py                     # 安装脚本
├── config.example.yaml          # 配置示例
├── .env.example                 # 环境变量示例
│
├── docs/                        # 设计文档（本目录）
│   ├── 00-PROJECT-OVERVIEW.md
│   ├── 01-ARCHITECTURE.md
│   ├── 02-API-DEPENDENCIES.md
│   ├── 03-MODULE-config.md
│   ├── 04-MODULE-scanner.md
│   ├── 05-MODULE-parser.md
│   ├── 06-MODULE-converter.md
│   ├── 07-MODULE-image-uploader.md
│   ├── 08-MODULE-notion-client.md
│   ├── 09-MODULE-state-manager.md
│   ├── 10-MODULE-orchestrator.md
│   ├── 11-ERROR-HANDLING.md
│   └── 12-TESTING-STRATEGY.md
│
├── src/                         # 源代码
│   ├── __init__.py
│   ├── main.py                  # 主入口
│   │
│   ├── config/                  # 配置管理
│   │   ├── __init__.py
│   │   └── config_manager.py
│   │
│   ├── scanner/                 # Vault 扫描
│   │   ├── __init__.py
│   │   └── vault_scanner.py
│   │
│   ├── parser/                  # Markdown 解析
│   │   ├── __init__.py
│   │   ├── markdown_parser.py
│   │   ├── wikilink_parser.py
│   │   └── frontmatter_parser.py
│   │
│   ├── converter/               # Notion 转换
│   │   ├── __init__.py
│   │   ├── block_converter.py
│   │   └── rich_text_builder.py
│   │
│   ├── uploader/                # 图片上传
│   │   ├── __init__.py
│   │   └── image_uploader.py
│   │
│   ├── notion/                  # Notion API
│   │   ├── __init__.py
│   │   ├── client.py
│   │   └── rate_limiter.py
│   │
│   ├── state/                   # 状态管理
│   │   ├── __init__.py
│   │   ├── state_manager.py
│   │   └── database.py
│   │
│   ├── orchestrator/            # 主编排
│   │   ├── __init__.py
│   │   └── migration_orchestrator.py
│   │
│   └── utils/                   # 工具函数
│       ├── __init__.py
│       ├── logger.py
│       ├── progress.py
│       └── validators.py
│
├── tests/                       # 测试
│   ├── __init__.py
│   ├── unit/                    # 单元测试
│   ├── integration/             # 集成测试
│   └── fixtures/                # 测试数据
│
└── scripts/                     # 辅助脚本
    ├── setup_notion.py          # Notion 设置向导
    ├── verify_migration.py      # 迁移验证
    └── rollback.py              # 回滚脚本
```

---

## 🎯 功能需求

### 必须支持（P0）
- [x] Markdown 基础语法（标题、段落、列表、代码块）
- [x] 双向链接转换 `[[note]]` → Notion 页面链接
- [x] 图片上传和引用 `![[image.png]]`
- [x] 文件夹结构保留
- [x] 任务列表 `- [ ]` / `- [x]`
- [x] 表格转换
- [x] 代码块语言标识
- [x] 断点续传
- [x] 错误恢复
- [x] 进度跟踪

### 应该支持（P1）
- [x] 标签转换（内联 `#tag` 和 YAML frontmatter）
- [x] 粗体、斜体、删除线等行内格式
- [x] 引用块 `>`
- [x] 水平分隔线 `---`
- [x] 嵌套列表（>2 层）
- [x] HEIC 图片格式转换
- [x] 大图片自动压缩
- [x] 并发处理（速率限制内）
- [x] 详细日志
- [x] 迁移报告

### 可以支持（P2）
- [ ] Callouts/Admonitions `> [!note]`
- [ ] 数学公式 `$...$` / `$$...$$`
- [ ] 脚注 `[^1]`
- [ ] 高亮 `==text==`
- [ ] 别名链接 `[[note|alias]]`
- [ ] 标题链接 `[[note#heading]]`

### 不支持（Out of Scope）
- [ ] Block references `^block-id`
- [ ] Dataview 查询
- [ ] Canvas 文件
- [ ] PDF 嵌入（转为文件附件）
- [ ] 音频/视频嵌入
- [ ] 插件特定语法

---

## 🚀 使用流程

### 1. 准备阶段
```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入 NOTION_TOKEN 和 PARENT_PAGE_ID

# 配置迁移选项
cp config.example.yaml config.yaml
# 编辑 config.yaml，设置 vault_path 等参数
```

### 2. 测试运行（Dry Run）
```bash
# 分析 vault，不实际迁移
python src/main.py --dry-run

# 查看分析报告
cat dry_run_report.json
```

### 3. 正式迁移
```bash
# 开始迁移
python src/main.py --config config.yaml

# 实时查看日志
tail -f migration.log
```

### 4. 失败恢复
```bash
# 如果中途失败，可以恢复
python src/main.py --resume

# 查看失败的文件
python scripts/verify_migration.py --show-failed
```

### 5. 验证结果
```bash
# 验证迁移完整性
python scripts/verify_migration.py

# 生成对比报告
python scripts/verify_migration.py --generate-report
```

---

## ⚠️ 已知限制

### Notion API 限制
1. **速率限制**: 3 requests/second per integration
2. **Block 限制**: 单次请求最多 100 blocks
3. **文件大小**: 单个文件最大 20 MB
4. **嵌套深度**: 虽然 API 支持深层嵌套，但过深可能影响性能

### 格式转换限制
1. **表格**: Notion API 不支持原生表格，转换为列表
2. **Callouts**: 样式选项有限
3. **数学公式**: 可能需要手动调整
4. **复杂嵌套**: 超过 3 层的嵌套可能显示异常

### 性能限制
1. **大型 Vault**: 1000+ 笔记可能需要数小时
2. **大量图片**: 图片上传是瓶颈
3. **网络依赖**: 需要稳定的网络连接

---

## 📈 成功指标

### 迁移成功率
- **目标**: >95% 文件成功迁移
- **测量**: 成功文件数 / 总文件数

### 链接完整性
- **目标**: >90% 链接正确解析
- **测量**: 有效链接数 / 总链接数

### 图片完整性
- **目标**: >95% 图片成功上传
- **测量**: 成功图片数 / 总图片数

### 性能指标
- **目标**: 平均 2-3 秒/文件
- **测量**: 总耗时 / 文件数

### 用户满意度
- **目标**: 格式保真度 >85%
- **测量**: 人工抽样检查

---

## 🔐 安全考虑

### API Token 安全
- 使用环境变量存储 token
- 不在代码中硬编码
- 不提交到版本控制

### 数据隐私
- 本地处理，不上传到第三方服务
- 状态数据库仅存储元数据，不存储内容
- 支持迁移后清理临时文件

### 错误处理
- 敏感信息不记录到日志
- API 错误不暴露 token
- 失败时不丢失数据

---

## 📝 开发计划

### Phase 1: 基础框架（Week 1）
- [ ] 项目结构搭建
- [ ] 配置管理模块
- [ ] 状态管理模块
- [ ] 基础 CLI

### Phase 2: 核心功能（Week 2-3）
- [ ] Vault 扫描器
- [ ] Markdown 解析器
- [ ] Notion 转换器
- [ ] 图片上传器
- [ ] Notion 客户端

### Phase 3: 集成测试（Week 4）
- [ ] 主编排器
- [ ] 端到端测试
- [ ] 错误处理完善
- [ ] 性能优化

### Phase 4: 文档和发布（Week 5）
- [ ] 用户文档
- [ ] 示例和教程
- [ ] 发布到 GitHub
- [ ] 收集反馈

---

## 📞 支持和反馈

### 问题报告
- GitHub Issues: [项目地址]
- 邮件: [联系邮箱]

### 贡献指南
- 欢迎 Pull Requests
- 请遵循代码规范
- 添加测试用例

---

## 📄 许可证

MIT License

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31
**维护者**: [Your Name]

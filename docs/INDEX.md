# 📚 文档导航索引

欢迎查看 Obsidian to Notion Migration Tool 的完整设计文档！

---

## 🚀 快速开始

**新用户请从这里开始**:

1. 📖 [README.md](./README.md) - 项目介绍和快速开始指南
2. 📋 [PROJECT-SUMMARY.md](./PROJECT-SUMMARY.md) - 项目总结和开发路线图
3. ⚙️ [config.example.yaml](./config.example.yaml) - 配置文件示例

---

## 📐 设计文档

### 总体设计（必读）

| 文档 | 描述 | 大小 | 状态 |
|------|------|------|------|
| [00-PROJECT-OVERVIEW.md](./00-PROJECT-OVERVIEW.md) | 项目目标、需求、架构总览 | 14KB | ✅ 完成 |
| [01-ARCHITECTURE.md](./01-ARCHITECTURE.md) | 系统架构、数据流、接口设计 | 24KB | ✅ 完成 |
| [02-API-DEPENDENCIES.md](./02-API-DEPENDENCIES.md) | Notion API、外部依赖详解 | 16KB | ✅ 完成 |

### 模块设计（并发开发）

| 模块 | 文档 | 描述 | 状态 | 可并发 |
|------|------|------|------|--------|
| 配置管理 | 03-MODULE-config.md | 配置加载、验证、提供 | 📝 待创建 | ✅ |
| Vault扫描 | 04-MODULE-scanner.md | 扫描Obsidian目录 | 📝 待创建 | ✅ |
| Markdown解析 | 05-MODULE-parser.md | 解析Markdown内容 | 📝 待创建 | ✅ |
| Notion转换 | 06-MODULE-converter.md | 转换为Notion blocks | 📝 待创建 | ✅ |
| **图片上传** | [07-MODULE-image-uploader.md](./07-MODULE-image-uploader.md) | 图片上传和处理 | ✅ 完成 | ✅ |
| Notion客户端 | 08-MODULE-notion-client.md | Notion API封装 | 📝 待创建 | ✅ |
| 状态管理 | 09-MODULE-state-manager.md | 状态持久化和恢复 | 📝 待创建 | ✅ |
| **主编排器** | [10-MODULE-orchestrator.md](./10-MODULE-orchestrator.md) | 流程协调和编排 | ✅ 完成 | ⚠️ 依赖其他模块 |

### 支持文档

| 文档 | 描述 | 状态 |
|------|------|------|
| 11-ERROR-HANDLING.md | 错误处理和恢复策略 | 📝 待创建 |
| 12-TESTING-STRATEGY.md | 测试计划和用例 | 📝 待创建 |

---

## 📦 配置和依赖

| 文件 | 描述 | 大小 |
|------|------|------|
| [config.example.yaml](./config.example.yaml) | 配置文件示例（含详细注释） | 4.7KB |
| [requirements.txt](./requirements.txt) | Python依赖清单 | 1.4KB |
| .env.example | 环境变量示例 | 📝 待创建 |

---

## 🎯 按角色阅读

### 👨‍💼 项目经理 / 产品经理

**推荐阅读顺序**:
1. [README.md](./README.md) - 了解项目概况
2. [00-PROJECT-OVERVIEW.md](./00-PROJECT-OVERVIEW.md) - 项目目标和需求
3. [PROJECT-SUMMARY.md](./PROJECT-SUMMARY.md) - 开发路线图和时间估算

### 👨‍💻 开发工程师

**推荐阅读顺序**:
1. [01-ARCHITECTURE.md](./01-ARCHITECTURE.md) - 理解系统架构
2. [02-API-DEPENDENCIES.md](./02-API-DEPENDENCIES.md) - 了解API和依赖
3. 选择你负责的模块文档（07, 10 等）
4. [PROJECT-SUMMARY.md](./PROJECT-SUMMARY.md) - 查看开发建议

### 🧪 测试工程师

**推荐阅读顺序**:
1. [00-PROJECT-OVERVIEW.md](./00-PROJECT-OVERVIEW.md) - 了解功能需求
2. [01-ARCHITECTURE.md](./01-ARCHITECTURE.md) - 理解系统架构
3. 12-TESTING-STRATEGY.md（待创建）- 测试策略
4. 各模块文档中的测试用例部分

### 📚 技术文档编写者

**推荐阅读顺序**:
1. [PROJECT-SUMMARY.md](./PROJECT-SUMMARY.md) - 了解整体结构
2. 所有设计文档 - 理解技术细节
3. [README.md](./README.md) - 参考用户文档风格

---

## 🔍 按主题查找

### 🏗️ 架构和设计
- [01-ARCHITECTURE.md](./01-ARCHITECTURE.md) - 完整架构设计
- [00-PROJECT-OVERVIEW.md](./00-PROJECT-OVERVIEW.md) - 架构概览

### 🔌 API 和集成
- [02-API-DEPENDENCIES.md](./02-API-DEPENDENCIES.md) - Notion API详解
- 08-MODULE-notion-client.md - Notion客户端实现

### 📝 Markdown 处理
- 05-MODULE-parser.md - Markdown解析
- 06-MODULE-converter.md - Notion转换

### 🖼️ 图片处理
- [07-MODULE-image-uploader.md](./07-MODULE-image-uploader.md) - 完整实现

### 🔄 流程控制
- [10-MODULE-orchestrator.md](./10-MODULE-orchestrator.md) - 主编排器
- 09-MODULE-state-manager.md - 状态管理

### ⚙️ 配置和部署
- [config.example.yaml](./config.example.yaml) - 配置选项
- [README.md](./README.md) - 安装和配置指南

---

## 📊 文档统计

### 已完成文档
- ✅ 总体设计文档: 3 个（54KB）
- ✅ 模块设计文档: 2 个（41KB）
- ✅ 配置文件: 2 个（6.1KB）
- ✅ 项目文档: 2 个（11.6KB）

**总计**: 9 个文档，约 112KB

### 待创建文档（可选）
- 📝 模块设计: 6 个
- 📝 支持文档: 2 个
- 📝 环境配置: 1 个

---

## 🎓 学习路径

### 初学者路径（1-2小时）
```
README.md
  ↓
00-PROJECT-OVERVIEW.md
  ↓
config.example.yaml
  ↓
开始使用！
```

### 开发者路径（3-4小时）
```
README.md
  ↓
00-PROJECT-OVERVIEW.md
  ↓
01-ARCHITECTURE.md
  ↓
02-API-DEPENDENCIES.md
  ↓
选择模块文档
  ↓
开始开发！
```

### 深度学习路径（1-2天）
```
阅读所有文档
  ↓
理解完整架构
  ↓
查看代码示例
  ↓
运行测试
  ↓
贡献代码！
```

---

## 🔗 外部资源

### Notion 相关
- [Notion API 官方文档](https://developers.notion.com/)
- [notion-sdk-py GitHub](https://github.com/ramnes/notion-sdk-py)
- [Notion API 社区](https://developers.notion.com/community)

### Obsidian 相关
- [Obsidian 官网](https://obsidian.md/)
- [Obsidian 论坛](https://forum.obsidian.md/)
- [Obsidian 插件开发](https://docs.obsidian.md/Plugins/Getting+started/Build+a+plugin)

### Python 相关
- [Python 官方文档](https://docs.python.org/3/)
- [Pillow 文档](https://pillow.readthedocs.io/)
- [markdown-it-py 文档](https://markdown-it-py.readthedocs.io/)

---

## 📝 文档更新日志

### 2026-01-31
- ✅ 创建项目基础文档
- ✅ 完成总体设计文档（00-02）
- ✅ 完成图片上传器模块设计（07）
- ✅ 完成主编排器模块设计（10）
- ✅ 创建配置文件和依赖清单
- ✅ 创建项目总结和导航索引

---

## 🤝 贡献文档

如果你想贡献文档，请：

1. 遵循现有文档的格式和风格
2. 使用清晰的标题和结构
3. 提供代码示例和图表
4. 更新本导航索引

---

## 📞 获取帮助

- 📖 查看 [README.md](./README.md) 的故障排除部分
- 💬 在 GitHub Issues 提问
- 📧 发送邮件给维护者

---

**最后更新**: 2026-01-31
**文档版本**: 1.0.0
**维护者**: [Your Name]

---

## 🎉 开始你的旅程！

选择适合你的文档开始阅读，祝你使用愉快！

如果你是：
- 🆕 **新用户** → 从 [README.md](./README.md) 开始
- 👨‍💻 **开发者** → 从 [01-ARCHITECTURE.md](./01-ARCHITECTURE.md) 开始
- 🔧 **贡献者** → 从 [PROJECT-SUMMARY.md](./PROJECT-SUMMARY.md) 开始

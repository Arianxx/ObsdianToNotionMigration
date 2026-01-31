# 项目文档索引

欢迎查阅 Obsidian to Notion Migration Tool 的完整文档。

## 📚 文档结构

### 🏗️ 架构文档 (`architecture/`)

核心架构和设计文档：

- **[00-PROJECT-OVERVIEW.md](architecture/00-PROJECT-OVERVIEW.md)** - 项目总览
  - 项目背景和目标
  - 技术栈选择
  - 整体架构概述

- **[01-ARCHITECTURE.md](architecture/01-ARCHITECTURE.md)** - 系统架构
  - 分层架构设计
  - 模块依赖关系
  - 数据流图

- **[02-API-DEPENDENCIES.md](architecture/02-API-DEPENDENCIES.md)** - API 和依赖
  - Notion API 集成
  - 第三方库依赖
  - 版本兼容性

- **[11-ERROR-HANDLING.md](architecture/11-ERROR-HANDLING.md)** - 错误处理
  - 异常处理策略
  - 重试机制
  - 错误恢复

- **[12-TESTING-STRATEGY.md](architecture/12-TESTING-STRATEGY.md)** - 测试策略
  - 单元测试
  - 集成测试
  - E2E 测试

### 🔧 模块文档 (`modules/`)

8 个核心模块的详细设计：

- **[03-MODULE-config.md](modules/03-MODULE-config.md)** - ConfigManager
  - 配置文件加载
  - 环境变量支持
  - 配置验证

- **[04-MODULE-scanner.md](modules/04-MODULE-scanner.md)** - VaultScanner
  - Vault 扫描逻辑
  - 文件过滤
  - 元数据提取

- **[05-06-08-09-MODULES.md](modules/05-06-08-09-MODULES.md)** - 多个模块
  - MarkdownParser - Markdown 解析
  - NotionConverter - Notion 转换
  - NotionClient - API 客户端
  - StateManager - 状态管理

- **[07-MODULE-image-uploader.md](modules/07-MODULE-image-uploader.md)** - ImageUploader
  - 图片上传
  - 压缩处理
  - 格式转换

- **[10-MODULE-orchestrator.md](modules/10-MODULE-orchestrator.md)** - MigrationOrchestrator
  - 迁移编排
  - 6 阶段流程
  - 错误处理

### 📊 报告文档 (`reports/`)

项目完成和测试报告：

- **[PROJECT-COMPLETION-REPORT.md](reports/PROJECT-COMPLETION-REPORT.md)** - 项目完成报告
  - 最终统计数据
  - 生产就绪度评分
  - 已知问题

- **[FINAL-TEST-REPORT.md](reports/FINAL-TEST-REPORT.md)** - 最终测试报告
  - 测试覆盖率
  - 测试结果
  - 性能指标

- **[COVERAGE-IMPROVEMENT-REPORT.md](reports/COVERAGE-IMPROVEMENT-REPORT.md)** - 覆盖率改进报告
  - 覆盖率提升过程
  - 改进措施
  - 最终结果

- **[IMPLEMENTATION-COMPLETE.md](reports/IMPLEMENTATION-COMPLETE.md)** - 实现完成文档
  - 功能实现清单
  - 技术债务
  - 后续计划

- **[TEST-REPORT-FINAL.md](reports/TEST-REPORT-FINAL.md)** - 测试报告（最终版）
- **[TEST-REPORT.md](reports/TEST-REPORT.md)** - 测试报告
- **[COMPLETION-REPORT-FINAL.md](reports/COMPLETION-REPORT-FINAL.md)** - 完成报告（最终版）
- **[COMPLETION-REPORT.md](reports/COMPLETION-REPORT.md)** - 完成报告

### 📖 使用指南 (`guides/`)

用户和开发指南：

- **[MAIN-USAGE-GUIDE.md](guides/MAIN-USAGE-GUIDE.md)** - 主程序使用指南
  - CLI 命令详解
  - 使用示例
  - 常见场景

- **[MAIN-PY-IMPLEMENTATION-SUMMARY.md](guides/MAIN-PY-IMPLEMENTATION-SUMMARY.md)** - main.py 实现总结
  - 入口点设计
  - 命令行参数
  - 初始化流程

- **[PROJECT-SUMMARY.md](guides/PROJECT-SUMMARY.md)** - 项目总结
  - 项目亮点
  - 技术选型
  - 经验总结

- **[REMAINING-MODULES-OUTLINE.md](guides/REMAINING-MODULES-OUTLINE.md)** - 剩余模块大纲
  - 未实现功能
  - 规划路线图

### 📑 其他文档

- **[INDEX.md](INDEX.md)** - 文档总索引

## 🚀 快速开始

1. **新用户**: 从 [项目总览](architecture/00-PROJECT-OVERVIEW.md) 开始
2. **开发者**: 查看 [系统架构](architecture/01-ARCHITECTURE.md) 和各模块文档
3. **使用者**: 阅读 [使用指南](guides/MAIN-USAGE-GUIDE.md)
4. **贡献者**: 参考 [测试策略](architecture/12-TESTING-STRATEGY.md) 和 [CONTRIBUTING.md](../CONTRIBUTING.md)

## 📊 文档统计

- **架构文档**: 5 篇
- **模块文档**: 5 篇（覆盖 8 个模块）
- **报告文档**: 8 篇
- **使用指南**: 4 篇
- **总计**: 22+ 篇文档

## 🔗 相关链接

- [README.md](../README.md) - 项目主文档
- [CHANGELOG.md](../CHANGELOG.md) - 更新日志
- [CONTRIBUTING.md](../CONTRIBUTING.md) - 贡献指南
- [LICENSE](../LICENSE) - 开源协议

---

**提示**: 所有文档均使用中文编写，便于中文用户阅读和理解。

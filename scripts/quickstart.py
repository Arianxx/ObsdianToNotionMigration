#!/usr/bin/env python3
"""
快速开始脚本

这个脚本帮助你快速设置和运行迁移工具。
"""

import os
import sys
from pathlib import Path

def print_banner():
    """打印欢迎横幅"""
    print("=" * 70)
    print("  Obsidian to Notion Migration Tool - 快速开始")
    print("=" * 70)
    print()

def check_python_version():
    """检查 Python 版本"""
    if sys.version_info < (3, 9):
        print("❌ 错误: 需要 Python 3.9 或更高版本")
        print(f"   当前版本: Python {sys.version_info.major}.{sys.version_info.minor}")
        sys.exit(1)
    print(f"✅ Python 版本: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")

def check_dependencies():
    """检查依赖是否安装"""
    try:
        import yaml
        import notion_client
        import PIL
        print("✅ 核心依赖已安装")
        return True
    except ImportError as e:
        print(f"❌ 缺少依赖: {e.name}")
        print("   请运行: pip install -r requirements.txt")
        return False

def check_config():
    """检查配置文件"""
    config_path = Path("config.yaml")
    example_path = Path("config.example.yaml")

    if not config_path.exists():
        if example_path.exists():
            print("⚠️  未找到 config.yaml")
            print("   请复制 config.example.yaml 并配置:")
            print("   cp config.example.yaml config.yaml")
            return False
        else:
            print("❌ 未找到配置文件")
            return False

    print("✅ 配置文件存在")
    return True

def check_env_vars():
    """检查环境变量"""
    notion_token = os.getenv("NOTION_TOKEN")
    parent_page_id = os.getenv("NOTION_PARENT_PAGE_ID")

    if not notion_token:
        print("⚠️  未设置 NOTION_TOKEN 环境变量")
        print("   请在 .env 文件或配置文件中设置")
    else:
        print("✅ NOTION_TOKEN 已设置")

    if not parent_page_id:
        print("⚠️  未设置 NOTION_PARENT_PAGE_ID 环境变量")
        print("   请在 .env 文件或配置文件中设置")
    else:
        print("✅ NOTION_PARENT_PAGE_ID 已设置")

def show_next_steps():
    """显示下一步操作"""
    print()
    print("=" * 70)
    print("  下一步操作")
    print("=" * 70)
    print()
    print("1. 配置 Notion Integration:")
    print("   访问: https://www.notion.so/my-integrations")
    print()
    print("2. 编辑配置文件:")
    print("   nano config.yaml")
    print()
    print("3. 试运行（推荐）:")
    print("   python -m src.main migrate --config config.yaml --dry-run")
    print()
    print("4. 正式迁移:")
    print("   python -m src.main migrate --config config.yaml")
    print()
    print("5. 查看帮助:")
    print("   python -m src.main --help")
    print()

def main():
    """主函数"""
    print_banner()

    print("正在检查环境...")
    print()

    check_python_version()

    deps_ok = check_dependencies()
    if not deps_ok:
        print()
        print("请先安装依赖，然后重新运行此脚本。")
        sys.exit(1)

    config_ok = check_config()

    check_env_vars()

    print()
    if config_ok:
        print("✅ 环境检查完成！")
    else:
        print("⚠️  环境检查完成，但需要配置")

    show_next_steps()

if __name__ == "__main__":
    main()

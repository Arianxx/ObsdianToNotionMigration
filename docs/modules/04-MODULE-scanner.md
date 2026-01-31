# 模块设计：Vault 扫描器 (Vault Scanner)

## 📋 模块概述

**模块名称**: VaultScanner
**文件路径**: `src/scanner/vault_scanner.py`
**职责**: 扫描 Obsidian vault，收集所有 Markdown 文件的元数据

---

## 🎯 功能需求

### 核心功能
1. **目录遍历**: 递归扫描 vault 目录
2. **文件过滤**: 根据 include/exclude 模式过滤文件
3. **元数据提取**: 收集文件路径、大小、修改时间等
4. **哈希计算**: 计算文件哈希用于变更检测
5. **统计信息**: 提供扫描统计（文件数、总大小等）

### 输入
- vault_path: Vault 根目录路径
- include_patterns: 包含模式列表（如 `["**/*.md"]`）
- exclude_patterns: 排除模式列表（如 `[".obsidian/**"]`）

### 输出
- List[FileMetadata]: 文件元数据列表

---

## 🏗️ 类设计

```python
from dataclasses import dataclass
from typing import List, Optional
from pathlib import Path
from datetime import datetime
import hashlib
import os
import fnmatch

@dataclass
class FileMetadata:
    """文件元数据"""
    path: str                    # 绝对路径
    name: str                    # 文件名（不含扩展名）
    size: int                    # 文件大小（字节）
    modified_at: datetime        # 最后修改时间
    folder: str                  # 相对于 vault 的文件夹路径
    hash: str                    # MD5 哈希
    extension: str = ".md"       # 文件扩展名

    def __str__(self) -> str:
        return f"{self.name} ({self.size} bytes, {self.folder})"

@dataclass
class ScanStats:
    """扫描统计"""
    total_files: int = 0
    total_size: int = 0
    total_folders: int = 0
    scan_duration: float = 0.0

    def size_mb(self) -> float:
        """返回总大小（MB）"""
        return self.total_size / (1024 * 1024)

class VaultScanner:
    """Vault 扫描器"""

    def __init__(
        self,
        include_patterns: Optional[List[str]] = None,
        exclude_patterns: Optional[List[str]] = None
    ):
        """
        初始化扫描器

        Args:
            include_patterns: 包含模式（默认: ["**/*.md"]）
            exclude_patterns: 排除模式（默认: [".obsidian/**", ".trash/**"]）
        """
        self.include_patterns = include_patterns or ["**/*.md"]
        self.exclude_patterns = exclude_patterns or [
            ".obsidian/**",
            ".trash/**",
            "Templates/**",
            ".git/**"
        ]
        self.stats = ScanStats()

    def scan(self, vault_path: str) -> List[FileMetadata]:
        """
        扫描 vault

        Args:
            vault_path: Vault 根目录路径

        Returns:
            文件元数据列表

        Raises:
            FileNotFoundError: Vault 路径不存在
            NotADirectoryError: Vault 路径不是目录
        """
        import time
        start_time = time.time()

        vault_path_obj = Path(vault_path)

        # 验证路径
        if not vault_path_obj.exists():
            raise FileNotFoundError(f"Vault path does not exist: {vault_path}")
        if not vault_path_obj.is_dir():
            raise NotADirectoryError(f"Vault path is not a directory: {vault_path}")

        files = []
        folders = set()

        # 遍历目录
        for root, dirs, filenames in os.walk(vault_path):
            # 过滤目录（修改 dirs 会影响 os.walk 的行为）
            dirs[:] = [d for d in dirs if not self._should_exclude_dir(root, d, vault_path)]

            for filename in filenames:
                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, vault_path)

                # 检查是否应该包含
                if self._should_include(rel_path):
                    try:
                        metadata = self._extract_metadata(file_path, vault_path)
                        files.append(metadata)
                        folders.add(metadata.folder)
                    except Exception as e:
                        print(f"⚠️  Failed to process {file_path}: {e}")

        # 更新统计
        self.stats.total_files = len(files)
        self.stats.total_size = sum(f.size for f in files)
        self.stats.total_folders = len(folders)
        self.stats.scan_duration = time.time() - start_time

        return files

    def _should_include(self, rel_path: str) -> bool:
        """
        检查文件是否应该包含

        Args:
            rel_path: 相对于 vault 的路径

        Returns:
            是否包含
        """
        # 检查排除模式
        for pattern in self.exclude_patterns:
            if self._match_pattern(rel_path, pattern):
                return False

        # 检查包含模式
        for pattern in self.include_patterns:
            if self._match_pattern(rel_path, pattern):
                return True

        return False

    def _should_exclude_dir(self, root: str, dirname: str, vault_path: str) -> bool:
        """
        检查目录是否应该排除

        Args:
            root: 当前目录
            dirname: 子目录名
            vault_path: Vault 根路径

        Returns:
            是否排除
        """
        dir_path = os.path.join(root, dirname)
        rel_path = os.path.relpath(dir_path, vault_path)

        # 排除隐藏目录
        if dirname.startswith('.'):
            return True

        # 检查排除模式
        for pattern in self.exclude_patterns:
            # 目录模式匹配
            if self._match_pattern(rel_path, pattern.rstrip('/**')):
                return True

        return False

    def _match_pattern(self, path: str, pattern: str) -> bool:
        """
        匹配路径模式

        支持 glob 模式:
        - * 匹配任意字符（不含 /）
        - ** 匹配任意字符（含 /）
        - ? 匹配单个字符

        Args:
            path: 文件路径
            pattern: 匹配模式

        Returns:
            是否匹配
        """
        # 使用 pathlib 的 match 方法
        return Path(path).match(pattern)

    def _extract_metadata(self, file_path: str, vault_path: str) -> FileMetadata:
        """
        提取文件元数据

        Args:
            file_path: 文件绝对路径
            vault_path: Vault 根路径

        Returns:
            FileMetadata
        """
        path_obj = Path(file_path)
        stat = path_obj.stat()

        # 计算相对路径
        rel_path = os.path.relpath(file_path, vault_path)
        folder = os.path.dirname(rel_path)
        if folder == "":
            folder = "/"

        # 文件名（不含扩展名）
        name = path_obj.stem

        # 计算哈希
        file_hash = self._calculate_hash(file_path)

        return FileMetadata(
            path=str(path_obj.resolve()),
            name=name,
            size=stat.st_size,
            modified_at=datetime.fromtimestamp(stat.st_mtime),
            folder=folder,
            hash=file_hash,
            extension=path_obj.suffix
        )

    def _calculate_hash(self, file_path: str) -> str:
        """
        计算文件 MD5 哈希

        Args:
            file_path: 文件路径

        Returns:
            MD5 哈希字符串
        """
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            # 分块读取（避免大文件内存问题）
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def get_stats(self) -> ScanStats:
        """获取扫描统计"""
        return self.stats

    def print_stats(self) -> None:
        """打印扫描统计"""
        print(f"\n📊 Scan Statistics:")
        print(f"  Files: {self.stats.total_files}")
        print(f"  Folders: {self.stats.total_folders}")
        print(f"  Total Size: {self.stats.size_mb():.2f} MB")
        print(f"  Duration: {self.stats.scan_duration:.2f}s")
```

---

## 🔧 详细实现

### 模式匹配实现

```python
def _match_pattern(self, path: str, pattern: str) -> bool:
    """
    高级模式匹配实现

    支持的模式:
    - *.md: 匹配所有 .md 文件
    - **/*.md: 递归匹配所有 .md 文件
    - folder/*.md: 匹配特定文件夹下的 .md 文件
    - .obsidian/**: 匹配 .obsidian 目录下的所有文件
    """
    # 规范化路径（统一使用 / 分隔符）
    path = path.replace(os.sep, '/')
    pattern = pattern.replace(os.sep, '/')

    # 使用 pathlib 的 match 方法
    # 支持 ** 递归匹配
    return Path(path).match(pattern)
```

### 性能优化

```python
def scan_parallel(self, vault_path: str, max_workers: int = 4) -> List[FileMetadata]:
    """
    并发扫描（适用于大型 vault）

    Args:
        vault_path: Vault 路径
        max_workers: 最大工作线程数

    Returns:
        文件元数据列表
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    vault_path_obj = Path(vault_path)
    all_files = []

    # 收集所有文件路径
    for root, dirs, filenames in os.walk(vault_path):
        dirs[:] = [d for d in dirs if not self._should_exclude_dir(root, d, vault_path)]
        for filename in filenames:
            file_path = os.path.join(root, filename)
            rel_path = os.path.relpath(file_path, vault_path)
            if self._should_include(rel_path):
                all_files.append(file_path)

    # 并发提取元数据
    files = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(self._extract_metadata, fp, vault_path): fp
            for fp in all_files
        }

        for future in as_completed(futures):
            try:
                metadata = future.result()
                files.append(metadata)
            except Exception as e:
                file_path = futures[future]
                print(f"⚠️  Failed to process {file_path}: {e}")

    return files
```

---

## 🧪 测试用例

```python
import pytest
from pathlib import Path
import tempfile
import os

class TestVaultScanner:
    @pytest.fixture
    def temp_vault(self):
        """创建临时 vault"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault = Path(tmpdir)

            # 创建测试文件
            (vault / "note1.md").write_text("# Note 1")
            (vault / "note2.md").write_text("# Note 2")

            # 创建子文件夹
            (vault / "folder1").mkdir()
            (vault / "folder1" / "note3.md").write_text("# Note 3")

            # 创建应该排除的文件
            (vault / ".obsidian").mkdir()
            (vault / ".obsidian" / "config.json").write_text("{}")

            yield str(vault)

    def test_basic_scan(self, temp_vault):
        """测试基本扫描"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        assert len(files) == 3
        assert all(f.extension == ".md" for f in files)

    def test_exclude_patterns(self, temp_vault):
        """测试排除模式"""
        scanner = VaultScanner(
            exclude_patterns=[".obsidian/**", "folder1/**"]
        )
        files = scanner.scan(temp_vault)

        assert len(files) == 2
        assert all("folder1" not in f.path for f in files)

    def test_include_patterns(self, temp_vault):
        """测试包含模式"""
        scanner = VaultScanner(
            include_patterns=["folder1/**/*.md"]
        )
        files = scanner.scan(temp_vault)

        assert len(files) == 1
        assert "folder1" in files[0].path

    def test_file_metadata(self, temp_vault):
        """测试元数据提取"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)

        file = files[0]
        assert file.name is not None
        assert file.size > 0
        assert file.modified_at is not None
        assert len(file.hash) == 32  # MD5 长度

    def test_stats(self, temp_vault):
        """测试统计信息"""
        scanner = VaultScanner()
        files = scanner.scan(temp_vault)
        stats = scanner.get_stats()

        assert stats.total_files == 3
        assert stats.total_size > 0
        assert stats.scan_duration > 0

    def test_empty_vault(self):
        """测试空 vault"""
        with tempfile.TemporaryDirectory() as tmpdir:
            scanner = VaultScanner()
            files = scanner.scan(tmpdir)
            assert len(files) == 0

    def test_nonexistent_vault(self):
        """测试不存在的 vault"""
        scanner = VaultScanner()
        with pytest.raises(FileNotFoundError):
            scanner.scan("/nonexistent/path")

    def test_hash_consistency(self, temp_vault):
        """测试哈希一致性"""
        scanner = VaultScanner()
        files1 = scanner.scan(temp_vault)
        files2 = scanner.scan(temp_vault)

        # 相同文件应该有相同的哈希
        hash_map1 = {f.name: f.hash for f in files1}
        hash_map2 = {f.name: f.hash for f in files2}
        assert hash_map1 == hash_map2
```

---

## 📊 使用示例

```python
from scanner.vault_scanner import VaultScanner

# 1. 基本使用
scanner = VaultScanner()
files = scanner.scan("/path/to/vault")

print(f"Found {len(files)} files")
for file in files:
    print(f"  - {file.name} ({file.size} bytes)")

# 2. 自定义模式
scanner = VaultScanner(
    include_patterns=["**/*.md"],
    exclude_patterns=[
        ".obsidian/**",
        ".trash/**",
        "Templates/**"
    ]
)
files = scanner.scan("/path/to/vault")

# 3. 查看统计
scanner.print_stats()

# 4. 过滤结果
# 只获取最近修改的文件
from datetime import datetime, timedelta
recent_files = [
    f for f in files
    if f.modified_at > datetime.now() - timedelta(days=7)
]

# 只获取大文件
large_files = [f for f in files if f.size > 1024 * 1024]  # > 1MB

# 按文件夹分组
from collections import defaultdict
by_folder = defaultdict(list)
for file in files:
    by_folder[file.folder].append(file)

# 5. 并发扫描（大型 vault）
files = scanner.scan_parallel("/path/to/vault", max_workers=4)
```

---

## 🔧 集成示例

```python
# 在主编排器中使用
class MigrationOrchestrator:
    def _phase_scan(self) -> List[FileMetadata]:
        """阶段1：扫描 Vault"""
        scanner = VaultScanner(
            include_patterns=self.config.vault.include_patterns,
            exclude_patterns=self.config.vault.exclude_patterns
        )

        print(f"🔍 Scanning vault: {self.config.vault.path}")
        files = scanner.scan(self.config.vault.path)

        # 打印统计
        scanner.print_stats()

        # 保存到状态数据库
        for file in files:
            self.state.save_file_metadata(
                migration_id=self.migration_id,
                file_metadata=file
            )

        return files
```

---

## 📝 依赖接口

### 输入依赖
- vault_path: Vault 根目录路径
- include_patterns: 包含模式列表
- exclude_patterns: 排除模式列表

### 输出接口
- `scan()`: 扫描入口
- `FileMetadata`: 文件元数据对象
- `ScanStats`: 扫描统计对象

### 外部依赖
- Python 标准库: `os`, `pathlib`, `hashlib`, `fnmatch`

---

## ⚡ 性能考虑

### 优化策略
1. **并发扫描**: 对于大型 vault（>1000 文件），使用 `scan_parallel()`
2. **哈希缓存**: 如果文件未修改，可以复用之前的哈希
3. **增量扫描**: 只扫描修改过的文件

### 性能指标
- 小型 vault (<100 文件): <1 秒
- 中型 vault (100-1000 文件): 1-5 秒
- 大型 vault (>1000 文件): 5-30 秒

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31
**可并发开发**: ✅ 是（无依赖）

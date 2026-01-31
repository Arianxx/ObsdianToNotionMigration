# 模块设计：图片上传器 (Image Uploader)

## 📋 模块概述

**模块名称**: ImageUploader
**文件路径**: `src/uploader/image_uploader.py`
**职责**: 处理 Obsidian 图片上传到 Notion，包括路径解析、格式转换、压缩优化

---

## 🎯 功能需求

### 核心功能
1. **路径解析**: 将 Obsidian 图片引用解析为实际文件路径
2. **格式转换**: HEIC → JPEG
3. **图片压缩**: 超过 20MB 的图片自动压缩
4. **批量上传**: 支持并发上传（速率限制内）
5. **去重优化**: 相同图片只上传一次
6. **错误处理**: 文件不存在、上传失败等

### 输入
- 图片引用列表: `List[ImageRef]`
- Vault 根路径: `str`
- Notion API token: `str`

### 输出
- 上传映射: `Dict[str, str]`  # {local_path: upload_id}
- 上传统计: `UploadStats`

---

## 🏗️ 类设计

```python
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import hashlib
import os
from PIL import Image
from notion_client import Client

@dataclass
class ImageRef:
    """图片引用"""
    ref_text: str          # ![[image.png]]
    file_name: str         # image.png
    resolved_path: Optional[str] = None
    start_pos: int = 0
    end_pos: int = 0

@dataclass
class UploadStats:
    """上传统计"""
    total: int = 0
    uploaded: int = 0
    cached: int = 0
    failed: int = 0
    optimized: int = 0
    total_size_mb: float = 0.0
    upload_duration: float = 0.0

class ImageUploader:
    """图片上传器"""

    def __init__(
        self,
        notion_client: Client,
        vault_root: str,
        max_size_mb: int = 18,
        convert_heic: bool = True,
        quality: int = 85
    ):
        """
        初始化图片上传器

        Args:
            notion_client: Notion API 客户端
            vault_root: Obsidian vault 根目录
            max_size_mb: 最大图片大小（MB），超过则压缩
            convert_heic: 是否转换 HEIC 格式
            quality: JPEG 压缩质量 (1-100)
        """
        self.notion = notion_client
        self.vault_root = Path(vault_root)
        self.max_size_mb = max_size_mb
        self.convert_heic = convert_heic
        self.quality = quality

        # 缓存：避免重复上传
        self._upload_cache: Dict[str, str] = {}  # {file_hash: upload_id}

        # 统计
        self.stats = UploadStats()

    def upload_all(
        self,
        image_refs: List[ImageRef],
        max_workers: int = 3
    ) -> Dict[str, str]:
        """
        批量上传图片

        Args:
            image_refs: 图片引用列表
            max_workers: 最大并发数

        Returns:
            Dict[local_path, upload_id]
        """
        pass

    def upload_image(self, image_path: str) -> Optional[str]:
        """
        上传单个图片

        Args:
            image_path: 图片文件路径

        Returns:
            upload_id if successful, None otherwise
        """
        pass

    def resolve_image_path(
        self,
        image_ref: str,
        note_dir: str
    ) -> Optional[str]:
        """
        解析图片引用到实际文件路径

        Args:
            image_ref: 图片引用（如 "image.png" 或 "folder/image.png"）
            note_dir: 笔记所在目录

        Returns:
            绝对路径 or None
        """
        pass

    def _preprocess_image(self, image_path: str) -> str:
        """
        预处理图片：格式转换、压缩

        Args:
            image_path: 原始图片路径

        Returns:
            处理后的图片路径（可能是临时文件）
        """
        pass

    def _convert_heic_to_jpeg(self, heic_path: str) -> str:
        """转换 HEIC 到 JPEG"""
        pass

    def _compress_image(self, image_path: str, target_mb: float) -> str:
        """压缩图片到目标大小"""
        pass

    def _upload_to_notion(self, image_path: str) -> Optional[str]:
        """上传到 Notion（3步流程）"""
        pass

    def _get_file_hash(self, file_path: str) -> str:
        """计算文件哈希（用于缓存）"""
        pass

    def _get_content_type(self, filename: str) -> str:
        """获取 MIME 类型"""
        pass

    def create_image_block(
        self,
        upload_id: str,
        caption: str = ""
    ) -> Dict:
        """创建图片 block 对象"""
        pass

    def get_stats(self) -> UploadStats:
        """获取上传统计"""
        return self.stats
```

---

## 🔧 详细实现

### 1. 路径解析

```python
def resolve_image_path(
    self,
    image_ref: str,
    note_dir: str
) -> Optional[str]:
    """
    解析图片引用到实际文件路径

    Obsidian 图片解析策略：
    1. 相对于笔记目录
    2. 笔记目录下的 Attachments 文件夹
    3. 全局搜索（Obsidian 特性：唯一文件名）

    Args:
        image_ref: 图片引用（如 "image.png" 或 "folder/image.png"）
        note_dir: 笔记所在目录

    Returns:
        绝对路径 or None
    """
    from urllib.parse import unquote

    # URL 解码（处理空格等特殊字符）
    image_ref = unquote(image_ref)

    note_path = Path(note_dir)

    # 策略1：相对于笔记目录
    candidate = note_path / image_ref
    if candidate.exists() and candidate.is_file():
        return str(candidate.resolve())

    # 策略2：Attachments 文件夹
    filename = Path(image_ref).name
    candidate = note_path / "Attachments" / filename
    if candidate.exists() and candidate.is_file():
        return str(candidate.resolve())

    # 策略3：全局搜索
    for root, dirs, files in os.walk(self.vault_root):
        if filename in files:
            candidate = Path(root) / filename
            if candidate.is_file():
                return str(candidate.resolve())

    # 未找到
    print(f"⚠️  Image not found: {image_ref}")
    return None
```

### 2. 图片预处理

```python
def _preprocess_image(self, image_path: str) -> str:
    """
    预处理图片：格式转换、压缩

    Args:
        image_path: 原始图片路径

    Returns:
        处理后的图片路径（可能是临时文件）
    """
    path = Path(image_path)
    ext = path.suffix.lower()

    # 检查文件大小
    size_mb = path.stat().st_size / (1024 * 1024)

    # HEIC 转换
    if ext == '.heic' and self.convert_heic:
        print(f"🔄 Converting HEIC: {path.name}")
        processed_path = self._convert_heic_to_jpeg(image_path)
        self.stats.optimized += 1
        return processed_path

    # 大文件压缩
    if size_mb > self.max_size_mb:
        print(f"🔄 Compressing ({size_mb:.1f}MB): {path.name}")
        processed_path = self._compress_image(image_path, self.max_size_mb)
        self.stats.optimized += 1
        return processed_path

    return image_path


def _convert_heic_to_jpeg(self, heic_path: str) -> str:
    """
    转换 HEIC 到 JPEG

    Args:
        heic_path: HEIC 文件路径

    Returns:
        JPEG 文件路径（临时文件）
    """
    try:
        from pillow_heif import register_heif_opener
        register_heif_opener()
    except ImportError:
        print("⚠️  pillow-heif not installed, skipping HEIC conversion")
        return heic_path

    img = Image.open(heic_path)

    # 转换 RGBA 到 RGB
    if img.mode in ('RGBA', 'LA', 'P'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'RGBA':
            background.paste(img, mask=img.split()[-1])
        else:
            background.paste(img)
        img = background

    # 保存为临时 JPEG
    temp_path = Path(heic_path).with_suffix('.jpg')
    temp_path = temp_path.parent / f"{temp_path.stem}_temp.jpg"
    img.save(temp_path, 'JPEG', quality=self.quality)

    return str(temp_path)


def _compress_image(self, image_path: str, target_mb: float) -> str:
    """
    压缩图片到目标大小

    Args:
        image_path: 原始图片路径
        target_mb: 目标大小（MB）

    Returns:
        压缩后的图片路径（临时文件）
    """
    img = Image.open(image_path)

    # 计算压缩质量
    current_mb = Path(image_path).stat().st_size / (1024 * 1024)
    quality = int(self.quality * (target_mb / current_mb))
    quality = max(60, min(95, quality))

    # 转换为 RGB（如果需要）
    if img.mode in ('RGBA', 'LA', 'P'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'RGBA':
            background.paste(img, mask=img.split()[-1])
        else:
            background.paste(img)
        img = background

    # 保存压缩版本
    temp_path = Path(image_path).with_suffix('.jpg')
    temp_path = temp_path.parent / f"{temp_path.stem}_compressed.jpg"
    img.save(temp_path, 'JPEG', quality=quality, optimize=True)

    return str(temp_path)
```

### 3. Notion 上传

```python
def _upload_to_notion(self, image_path: str) -> Optional[str]:
    """
    上传到 Notion（3步流程）

    Args:
        image_path: 图片文件路径

    Returns:
        upload_id if successful, None otherwise
    """
    import requests

    try:
        # 步骤1：创建上传对象
        filename = Path(image_path).name
        content_type = self._get_content_type(filename)

        headers = {
            "Authorization": f"Bearer {self.notion.token}",
            "Notion-Version": "2025-09-03",
            "Content-Type": "application/json"
        }

        payload = {
            "mode": "single_part",
            "filename": filename,
            "content_type": content_type
        }

        response = requests.post(
            "https://api.notion.com/v1/file_uploads",
            headers=headers,
            json=payload
        )

        if response.status_code != 200:
            print(f"❌ Create upload failed: {response.text}")
            return None

        upload_data = response.json()
        file_upload_id = upload_data["id"]

        # 步骤2：上传文件内容
        with open(image_path, 'rb') as f:
            files = {'file': (filename, f)}

            upload_headers = {
                "Authorization": f"Bearer {self.notion.token}",
                "Notion-Version": "2025-09-03"
            }

            response = requests.post(
                f"https://api.notion.com/v1/file_uploads/{file_upload_id}/send",
                headers=upload_headers,
                files=files
            )

        if response.status_code != 200:
            print(f"❌ Send file failed: {response.text}")
            return None

        return file_upload_id

    except Exception as e:
        print(f"❌ Upload error: {e}")
        return None


def _get_content_type(self, filename: str) -> str:
    """
    获取 MIME 类型

    Args:
        filename: 文件名

    Returns:
        MIME 类型字符串
    """
    mime_types = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
        '.heic': 'image/heic',
        '.svg': 'image/svg+xml',
        '.tiff': 'image/tiff',
        '.tif': 'image/tiff'
    }

    ext = Path(filename).suffix.lower()
    return mime_types.get(ext, 'application/octet-stream')
```

### 4. 批量上传

```python
def upload_all(
    self,
    image_refs: List[ImageRef],
    max_workers: int = 3
) -> Dict[str, str]:
    """
    批量上传图片

    Args:
        image_refs: 图片引用列表
        max_workers: 最大并发数

    Returns:
        Dict[local_path, upload_id]
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from tqdm import tqdm
    import time

    upload_map = {}
    self.stats.total = len(image_refs)

    # 解析所有路径
    resolved_images = []
    for ref in image_refs:
        if ref.resolved_path:
            resolved_images.append(ref.resolved_path)

    # 去重
    unique_images = list(set(resolved_images))
    print(f"📊 Total images: {len(resolved_images)}, Unique: {len(unique_images)}")

    # 并发上传
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(self.upload_image, img): img
            for img in unique_images
        }

        for future in tqdm(as_completed(futures), total=len(futures), desc="Uploading images"):
            image_path = futures[future]
            try:
                upload_id = future.result()
                if upload_id:
                    upload_map[image_path] = upload_id
                    self.stats.uploaded += 1
                else:
                    self.stats.failed += 1
            except Exception as e:
                print(f"❌ Upload failed for {image_path}: {e}")
                self.stats.failed += 1

            # 速率限制
            time.sleep(0.3)

    return upload_map


def upload_image(self, image_path: str) -> Optional[str]:
    """
    上传单个图片

    Args:
        image_path: 图片文件路径

    Returns:
        upload_id if successful, None otherwise
    """
    # 检查文件是否存在
    if not Path(image_path).exists():
        print(f"❌ File not found: {image_path}")
        return None

    # 检查缓存
    file_hash = self._get_file_hash(image_path)
    if file_hash in self._upload_cache:
        print(f"♻️  Using cached upload: {Path(image_path).name}")
        self.stats.cached += 1
        return self._upload_cache[file_hash]

    # 预处理
    processed_path = self._preprocess_image(image_path)

    try:
        # 上传
        upload_id = self._upload_to_notion(processed_path)

        if upload_id:
            # 缓存结果
            self._upload_cache[file_hash] = upload_id
            print(f"✅ Uploaded: {Path(image_path).name}")
            return upload_id
        else:
            return None

    finally:
        # 清理临时文件
        if processed_path != image_path and Path(processed_path).exists():
            Path(processed_path).unlink()


def _get_file_hash(self, file_path: str) -> str:
    """
    计算文件哈希（用于缓存）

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
```

### 5. 创建图片块

```python
def create_image_block(
    self,
    upload_id: str,
    caption: str = ""
) -> Dict:
    """
    创建图片 block 对象

    Args:
        upload_id: Notion 上传 ID
        caption: 图片标题（可选）

    Returns:
        Notion image block
    """
    block = {
        "object": "block",
        "type": "image",
        "image": {
            "type": "file_upload",
            "file_upload": {
                "id": upload_id
            }
        }
    }

    # 添加标题
    if caption:
        block["image"]["caption"] = [
            {
                "type": "text",
                "text": {"content": caption}
            }
        ]

    return block
```

---

## 🧪 测试用例

```python
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

class TestImageUploader:
    @pytest.fixture
    def uploader(self):
        mock_notion = Mock()
        return ImageUploader(
            notion_client=mock_notion,
            vault_root="/path/to/vault"
        )

    def test_resolve_image_path_relative(self, uploader, tmp_path):
        """测试相对路径解析"""
        # 创建测试文件
        note_dir = tmp_path / "notes"
        note_dir.mkdir()
        image_file = note_dir / "image.png"
        image_file.touch()

        result = uploader.resolve_image_path("image.png", str(note_dir))
        assert result == str(image_file.resolve())

    def test_resolve_image_path_attachments(self, uploader, tmp_path):
        """测试 Attachments 文件夹解析"""
        note_dir = tmp_path / "notes"
        attachments = note_dir / "Attachments"
        attachments.mkdir(parents=True)
        image_file = attachments / "image.png"
        image_file.touch()

        result = uploader.resolve_image_path("image.png", str(note_dir))
        assert result == str(image_file.resolve())

    def test_get_file_hash(self, uploader, tmp_path):
        """测试文件哈希计算"""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world")

        hash1 = uploader._get_file_hash(str(test_file))
        hash2 = uploader._get_file_hash(str(test_file))

        assert hash1 == hash2
        assert len(hash1) == 32  # MD5 长度

    def test_get_content_type(self, uploader):
        """测试 MIME 类型获取"""
        assert uploader._get_content_type("image.png") == "image/png"
        assert uploader._get_content_type("photo.jpg") == "image/jpeg"
        assert uploader._get_content_type("pic.JPEG") == "image/jpeg"

    @patch('requests.post')
    def test_upload_to_notion(self, mock_post, uploader, tmp_path):
        """测试 Notion 上传"""
        # Mock API 响应
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"id": "upload-123"}

        # 创建测试图片
        test_image = tmp_path / "test.png"
        test_image.write_bytes(b"fake image data")

        result = uploader._upload_to_notion(str(test_image))
        assert result == "upload-123"
        assert mock_post.call_count == 2  # 创建 + 上传
```

---

## 📊 性能考虑

### 并发控制
- 默认 3 个并发上传（Notion 速率限制）
- 每次上传后等待 0.3 秒

### 内存优化
- 分块读取文件计算哈希（避免大文件内存问题）
- 临时文件及时清理

### 缓存策略
- 基于文件哈希缓存上传结果
- 相同图片只上传一次

---

## 🔧 使用示例

```python
from notion_client import Client
from uploader.image_uploader import ImageUploader, ImageRef

# 初始化
notion = Client(auth="secret_xxx")
uploader = ImageUploader(
    notion_client=notion,
    vault_root="/path/to/vault",
    max_size_mb=18,
    convert_heic=True,
    quality=85
)

# 解析图片路径
image_refs = [
    ImageRef(ref_text="![[image1.png]]", file_name="image1.png"),
    ImageRef(ref_text="![[photo.jpg]]", file_name="photo.jpg")
]

for ref in image_refs:
    ref.resolved_path = uploader.resolve_image_path(
        ref.file_name,
        "/path/to/note/dir"
    )

# 批量上传
upload_map = uploader.upload_all(image_refs, max_workers=3)

# 查看统计
stats = uploader.get_stats()
print(f"Uploaded: {stats.uploaded}/{stats.total}")
print(f"Cached: {stats.cached}")
print(f"Failed: {stats.failed}")
print(f"Optimized: {stats.optimized}")

# 创建图片块
for path, upload_id in upload_map.items():
    block = uploader.create_image_block(upload_id, caption="My Image")
    # 添加到 Notion 页面...
```

---

## 🚨 错误处理

### 常见错误

1. **文件不存在**
   - 记录警告
   - 跳过该图片
   - 继续处理其他图片

2. **上传失败**
   - 重试 3 次（指数退避）
   - 记录错误信息
   - 标记为失败

3. **格式不支持**
   - 尝试转换为 JPEG
   - 如果失败，跳过

4. **文件过大**
   - 自动压缩
   - 如果仍超限，记录错误

---

## 📝 依赖接口

### 输入依赖
- `notion_client.Client`: Notion API 客户端
- `vault_root`: Vault 根目录路径

### 输出接口
- `upload_all()`: 批量上传入口
- `upload_image()`: 单个上传入口
- `create_image_block()`: 创建 Notion block

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31
**可并发开发**: ✅ 是

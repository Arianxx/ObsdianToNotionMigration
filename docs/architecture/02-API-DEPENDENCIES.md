# API 和外部依赖文档

## 🔌 Notion API 详解

### API 版本
- **当前版本**: `2025-09-03`
- **SDK**: `notion-client` (Python)
- **文档**: https://developers.notion.com/

### 认证

```python
from notion_client import Client

notion = Client(auth="secret_xxxxxxxxxxxxx")
```

**获取 Integration Token**:
1. 访问 https://www.notion.so/my-integrations
2. 点击 "New integration"
3. 设置名称和权限
4. 复制 "Internal Integration Secret"
5. 在目标页面添加 integration 连接

---

## 📄 核心 API 端点

### 1. Pages API

#### 创建页面
```python
# POST https://api.notion.com/v1/pages

response = notion.pages.create(
    parent={"page_id": "parent-page-id"},
    properties={
        "title": {
            "title": [
                {
                    "type": "text",
                    "text": {"content": "Page Title"}
                }
            ]
        }
    },
    children=[  # 可选：初始内容（最多 100 blocks）
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {"type": "text", "text": {"content": "Hello"}}
                ]
            }
        }
    ]
)

page_id = response["id"]
```

**响应示例**:
```json
{
  "object": "page",
  "id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
  "created_time": "2026-01-31T00:00:00.000Z",
  "last_edited_time": "2026-01-31T00:00:00.000Z",
  "parent": {
    "type": "page_id",
    "page_id": "parent-id"
  },
  "properties": {
    "title": {
      "id": "title",
      "type": "title",
      "title": [...]
    }
  }
}
```

#### 更新页面
```python
# PATCH https://api.notion.com/v1/pages/{page_id}

notion.pages.update(
    page_id="page-id",
    properties={
        "title": {
            "title": [{"type": "text", "text": {"content": "New Title"}}]
        }
    }
)
```

---

### 2. Blocks API

#### 添加子块
```python
# PATCH https://api.notion.com/v1/blocks/{block_id}/children

notion.blocks.children.append(
    block_id="page-id",
    children=[
        {
            "object": "block",
            "type": "heading_1",
            "heading_1": {
                "rich_text": [
                    {"type": "text", "text": {"content": "Heading"}}
                ]
            }
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {"type": "text", "text": {"content": "Content"}}
                ]
            }
        }
    ]
)
```

**限制**:
- 单次请求最多 100 blocks
- 嵌套深度：请求中最多 2 层
- 总嵌套深度：无限制（通过多次请求）

#### 获取块内容
```python
# GET https://api.notion.com/v1/blocks/{block_id}

block = notion.blocks.retrieve(block_id="block-id")
```

#### 删除块
```python
# DELETE https://api.notion.com/v1/blocks/{block_id}

notion.blocks.delete(block_id="block-id")
```

---

### 3. File Upload API

#### 创建上传对象
```python
# POST https://api.notion.com/v1/file_uploads

import requests

headers = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2025-09-03",
    "Content-Type": "application/json"
}

payload = {
    "mode": "single_part",
    "filename": "image.jpg",
    "content_type": "image/jpeg"
}

response = requests.post(
    "https://api.notion.com/v1/file_uploads",
    headers=headers,
    json=payload
)

upload_data = response.json()
file_upload_id = upload_data["id"]
```

**响应示例**:
```json
{
  "id": "file-upload-id",
  "upload_url": "https://api.notion.com/v1/file_uploads/{id}/send",
  "created_time": "2026-01-31T00:00:00.000Z"
}
```

#### 上传文件内容
```python
# POST https://api.notion.com/v1/file_uploads/{id}/send

with open("image.jpg", "rb") as f:
    files = {"file": f}

    upload_headers = {
        "Authorization": f"Bearer {NOTION_TOKEN}",
        "Notion-Version": "2025-09-03"
    }

    response = requests.post(
        f"https://api.notion.com/v1/file_uploads/{file_upload_id}/send",
        headers=upload_headers,
        files=files
    )
```

#### 附加到页面
```python
# 在 blocks.children.append 中使用

notion.blocks.children.append(
    block_id="page-id",
    children=[
        {
            "object": "block",
            "type": "image",
            "image": {
                "type": "file_upload",
                "file_upload": {
                    "id": file_upload_id
                }
            }
        }
    ]
)
```

**重要限制**:
- 文件必须在上传后 **1 小时内**附加到页面
- 单个文件最大 **20 MB**
- 支持格式: `.gif`, `.heic`, `.jpeg`, `.jpg`, `.png`, `.svg`, `.tif`, `.tiff`, `.webp`

---

## 📦 Notion Block 类型

### 文本块

#### Paragraph (段落)
```python
{
    "object": "block",
    "type": "paragraph",
    "paragraph": {
        "rich_text": [
            {
                "type": "text",
                "text": {"content": "This is a paragraph"},
                "annotations": {
                    "bold": False,
                    "italic": False,
                    "strikethrough": False,
                    "underline": False,
                    "code": False,
                    "color": "default"
                }
            }
        ]
    }
}
```

#### Headings (标题)
```python
# heading_1, heading_2, heading_3
{
    "object": "block",
    "type": "heading_1",
    "heading_1": {
        "rich_text": [
            {"type": "text", "text": {"content": "Heading 1"}}
        ],
        "color": "default",
        "is_toggleable": False
    }
}
```

### 列表块

#### Bulleted List (无序列表)
```python
{
    "object": "block",
    "type": "bulleted_list_item",
    "bulleted_list_item": {
        "rich_text": [
            {"type": "text", "text": {"content": "List item"}}
        ],
        "children": [  # 嵌套列表
            {
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [
                        {"type": "text", "text": {"content": "Nested item"}}
                    ]
                }
            }
        ]
    }
}
```

#### Numbered List (有序列表)
```python
{
    "object": "block",
    "type": "numbered_list_item",
    "numbered_list_item": {
        "rich_text": [
            {"type": "text", "text": {"content": "Item 1"}}
        ]
    }
}
```

#### To-Do List (任务列表)
```python
{
    "object": "block",
    "type": "to_do",
    "to_do": {
        "rich_text": [
            {"type": "text", "text": {"content": "Task"}}
        ],
        "checked": False
    }
}
```

### 代码块

```python
{
    "object": "block",
    "type": "code",
    "code": {
        "rich_text": [
            {"type": "text", "text": {"content": "print('Hello')"}}
        ],
        "language": "python",
        "caption": []
    }
}
```

**支持的语言**:
`abap`, `arduino`, `bash`, `basic`, `c`, `clojure`, `coffeescript`, `c++`, `c#`, `css`, `dart`, `diff`, `docker`, `elixir`, `elm`, `erlang`, `flow`, `fortran`, `f#`, `gherkin`, `glsl`, `go`, `graphql`, `groovy`, `haskell`, `html`, `java`, `javascript`, `json`, `julia`, `kotlin`, `latex`, `less`, `lisp`, `livescript`, `lua`, `makefile`, `markdown`, `markup`, `matlab`, `mermaid`, `nix`, `objective-c`, `ocaml`, `pascal`, `perl`, `php`, `plain text`, `powershell`, `prolog`, `protobuf`, `python`, `r`, `reason`, `ruby`, `rust`, `sass`, `scala`, `scheme`, `scss`, `shell`, `sql`, `swift`, `typescript`, `vb.net`, `verilog`, `vhdl`, `visual basic`, `webassembly`, `xml`, `yaml`, `java/c/c++/c#`

### 其他块

#### Quote (引用)
```python
{
    "object": "block",
    "type": "quote",
    "quote": {
        "rich_text": [
            {"type": "text", "text": {"content": "Quote text"}}
        ]
    }
}
```

#### Callout (标注)
```python
{
    "object": "block",
    "type": "callout",
    "callout": {
        "rich_text": [
            {"type": "text", "text": {"content": "Important note"}}
        ],
        "icon": {"emoji": "💡"},
        "color": "gray_background"
    }
}
```

#### Divider (分隔线)
```python
{
    "object": "block",
    "type": "divider",
    "divider": {}
}
```

#### Image (图片)
```python
# 外部 URL
{
    "object": "block",
    "type": "image",
    "image": {
        "type": "external",
        "external": {"url": "https://example.com/image.png"}
    }
}

# 上传的文件
{
    "object": "block",
    "type": "image",
    "image": {
        "type": "file_upload",
        "file_upload": {"id": "file-upload-id"}
    }
}
```

#### Equation (数学公式)
```python
{
    "object": "block",
    "type": "equation",
    "equation": {
        "expression": "E = mc^2"
    }
}
```

---

## 🚦 速率限制

### 限制规则
- **每个 integration**: 3 requests/second
- **突发**: 最多 10 requests
- **超限响应**: `429 Too Many Requests`

### 处理策略

```python
import time
from collections import deque

class RateLimiter:
    def __init__(self, max_rps=3):
        self.max_rps = max_rps
        self.requests = deque()

    def acquire(self):
        now = time.time()

        # 移除 1 秒前的请求
        while self.requests and self.requests[0] < now - 1:
            self.requests.popleft()

        # 如果达到限制，等待
        if len(self.requests) >= self.max_rps:
            sleep_time = 1 - (now - self.requests[0])
            if sleep_time > 0:
                time.sleep(sleep_time)
            self.requests.popleft()

        self.requests.append(time.time())
```

### 重试策略

```python
from notion_client import APIResponseError

def api_call_with_retry(func, *args, max_retries=3, **kwargs):
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except APIResponseError as e:
            if e.status == 429:  # Rate limited
                wait_time = 2 ** attempt  # 指数退避
                time.sleep(wait_time)
            else:
                raise
    raise Exception("Max retries exceeded")
```

---

## 🔗 Rich Text 格式

### 基础文本
```python
{
    "type": "text",
    "text": {
        "content": "Hello world",
        "link": None  # 或 {"url": "https://..."}
    },
    "annotations": {
        "bold": False,
        "italic": False,
        "strikethrough": False,
        "underline": False,
        "code": False,
        "color": "default"
    }
}
```

### 链接
```python
{
    "type": "text",
    "text": {
        "content": "Click here",
        "link": {"url": "https://example.com"}
    }
}
```

### 页面提及
```python
{
    "type": "mention",
    "mention": {
        "type": "page",
        "page": {"id": "page-id"}
    }
}
```

### 颜色选项
`default`, `gray`, `brown`, `orange`, `yellow`, `green`, `blue`, `purple`, `pink`, `red`, `gray_background`, `brown_background`, `orange_background`, `yellow_background`, `green_background`, `blue_background`, `purple_background`, `pink_background`, `red_background`

---

## 📚 Python 依赖详解

### notion-client

```bash
pip install notion-client==2.2.1
```

**基础用法**:
```python
from notion_client import Client

notion = Client(auth=os.environ["NOTION_TOKEN"])

# 创建页面
page = notion.pages.create(...)

# 添加块
notion.blocks.children.append(...)

# 查询数据库
results = notion.databases.query(database_id="...")
```

**异常处理**:
```python
from notion_client import APIResponseError, APIErrorCode

try:
    notion.pages.create(...)
except APIResponseError as e:
    print(f"Status: {e.status}")
    print(f"Code: {e.code}")
    print(f"Message: {e.message}")
```

### Pillow (图片处理)

```bash
pip install pillow==10.2.0
```

**用法**:
```python
from PIL import Image

# 打开图片
img = Image.open("image.jpg")

# 获取信息
print(img.size, img.format, img.mode)

# 压缩
img.save("compressed.jpg", quality=85, optimize=True)

# 转换格式
img.convert("RGB").save("output.jpg")

# 调整大小
img.thumbnail((800, 800))
```

### pillow-heif (HEIC 支持)

```bash
pip install pillow-heif==0.15.0
```

**用法**:
```python
from pillow_heif import register_heif_opener

# 注册 HEIF 格式支持
register_heif_opener()

# 之后可以直接用 Pillow 打开 HEIC
img = Image.open("photo.heic")
img.save("photo.jpg", "JPEG")
```

### markdown-it-py (Markdown 解析)

```bash
pip install markdown-it-py==3.0.0
```

**用法**:
```python
from markdown_it import MarkdownIt

md = MarkdownIt()
tokens = md.parse("# Heading\\n\\nParagraph")

for token in tokens:
    print(token.type, token.tag, token.content)
```

### tqdm (进度条)

```bash
pip install tqdm==4.66.1
```

**用法**:
```python
from tqdm import tqdm

for item in tqdm(items, desc="Processing"):
    process(item)
```

### python-dotenv (环境变量)

```bash
pip install python-dotenv==1.0.0
```

**用法**:
```python
from dotenv import load_dotenv
import os

load_dotenv()
token = os.getenv("NOTION_TOKEN")
```

---

## 🗄️ SQLite (状态存储)

### 数据库 Schema

```sql
-- 迁移状态表
CREATE TABLE migrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    status TEXT CHECK(status IN ('in_progress', 'completed', 'failed')),
    vault_path TEXT NOT NULL,
    notion_parent_id TEXT NOT NULL
);

-- 文件状态表
CREATE TABLE files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    migration_id INTEGER NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    file_hash TEXT NOT NULL,
    notion_page_id TEXT,
    status TEXT CHECK(status IN ('pending', 'processing', 'completed', 'failed')),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (migration_id) REFERENCES migrations(id)
);

-- 图片上传表
CREATE TABLE images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    local_path TEXT NOT NULL UNIQUE,
    file_hash TEXT NOT NULL,
    notion_upload_id TEXT,
    file_size INTEGER,
    status TEXT CHECK(status IN ('pending', 'uploaded', 'failed')),
    uploaded_at TIMESTAMP,
    UNIQUE(file_hash)  -- 避免重复上传
);

-- 链接映射表
CREATE TABLE links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file_id INTEGER NOT NULL,
    target_note_name TEXT NOT NULL,
    target_page_id TEXT,
    resolved BOOLEAN DEFAULT 0,
    FOREIGN KEY (source_file_id) REFERENCES files(id)
);

-- 索引
CREATE INDEX idx_files_status ON files(status);
CREATE INDEX idx_files_migration ON files(migration_id);
CREATE INDEX idx_images_hash ON images(file_hash);
CREATE INDEX idx_links_source ON links(source_file_id);
```

### Python 使用

```python
import sqlite3

conn = sqlite3.connect("migration_state.db")
cursor = conn.cursor()

# 插入
cursor.execute("""
    INSERT INTO files (migration_id, file_path, file_hash, status)
    VALUES (?, ?, ?, ?)
""", (1, "/path/to/note.md", "abc123", "pending"))

# 查询
cursor.execute("SELECT * FROM files WHERE status = ?", ("pending",))
rows = cursor.fetchall()

# 更新
cursor.execute("""
    UPDATE files SET status = ?, notion_page_id = ? WHERE file_path = ?
""", ("completed", "page-id", "/path/to/note.md"))

conn.commit()
conn.close()
```

---

## 🔒 安全最佳实践

### 1. Token 管理
```python
# ✅ 正确：使用环境变量
import os
token = os.getenv("NOTION_TOKEN")

# ❌ 错误：硬编码
token = "secret_xxxxxxxxxxxxx"
```

### 2. 错误日志
```python
# ✅ 正确：不记录敏感信息
logger.error(f"API call failed: {e.code}")

# ❌ 错误：记录完整响应（可能包含 token）
logger.error(f"API call failed: {e}")
```

### 3. 文件权限
```bash
# .env 文件权限
chmod 600 .env

# 数据库文件权限
chmod 600 migration_state.db
```

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31

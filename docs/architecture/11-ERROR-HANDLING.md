# 11 - 错误处理策略 (Error Handling)

## 📋 错误分类

### 1. 可恢复错误 (Recoverable Errors)

**特征**: 临时性错误，重试可能成功

**类型**:
- 网络超时
- 速率限制 (429 Too Many Requests)
- 临时 API 错误 (5xx)
- 临时文件锁定

**处理策略**: 重试（指数退避）

```python
class RecoverableError(Exception):
    """可恢复错误"""
    pass

def process_with_retry(func, *args, max_retries=3, **kwargs):
    """带重试的处理"""
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except RecoverableError as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 指数退避: 1s, 2s, 4s
                logger.warning(f"Retry {attempt + 1}/{max_retries}: {e}")
                time.sleep(wait_time)
            else:
                logger.error(f"Max retries exceeded: {e}")
                raise
```

---

### 2. 不可恢复错误 (Non-Recoverable Errors)

**特征**: 单个项目的错误，不影响其他项目

**类型**:
- 认证失败 (401)
- 权限不足 (403)
- 文件不存在
- 格式错误
- 无效的 Markdown 语法

**处理策略**: 记录错误，跳过该项，继续处理

```python
class NonRecoverableError(Exception):
    """不可恢复错误"""
    pass

def process_file(file_path):
    """处理单个文件"""
    try:
        # 处理逻辑
        migrate_file(file_path)
        return {"status": "success", "file": file_path}

    except NonRecoverableError as e:
        logger.error(f"Skipping {file_path}: {e}")
        state_manager.mark_file_failed(file_path, str(e))
        return {"status": "failed", "file": file_path, "error": str(e)}

    except Exception as e:
        logger.exception(f"Unexpected error for {file_path}")
        return {"status": "failed", "file": file_path, "error": str(e)}
```

---

### 3. 致命错误 (Fatal Errors)

**特征**: 影响整个迁移，必须停止

**类型**:
- 配置错误（无效的 token、parent_id）
- 数据库损坏
- 磁盘空间不足
- 内存不足

**处理策略**: 停止迁移，报告错误

```python
class FatalError(Exception):
    """致命错误"""
    pass

def run_migration():
    """运行迁移"""
    try:
        # 验证配置
        validate_config()

        # 执行迁移
        migrate()

    except FatalError as e:
        logger.critical(f"Fatal error: {e}")
        logger.critical("Migration aborted")
        sys.exit(1)

    except Exception as e:
        logger.critical(f"Unexpected fatal error: {e}", exc_info=True)
        sys.exit(1)
```

---

## 🔧 错误处理实现

### 统一错误处理装饰器

```python
from functools import wraps
import logging

logger = logging.getLogger(__name__)

def handle_errors(
    recoverable_exceptions=(RecoverableError,),
    non_recoverable_exceptions=(NonRecoverableError,),
    max_retries=3
):
    """统一错误处理装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)

                except recoverable_exceptions as e:
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt
                        logger.warning(f"Retry {attempt + 1}: {e}")
                        time.sleep(wait_time)
                    else:
                        raise

                except non_recoverable_exceptions as e:
                    logger.error(f"Non-recoverable error: {e}")
                    return None

                except FatalError:
                    raise

                except Exception as e:
                    logger.exception(f"Unexpected error in {func.__name__}")
                    raise

        return wrapper
    return decorator

# 使用示例
@handle_errors()
def upload_image(image_path):
    # 上传逻辑
    pass
```

---

### Notion API 错误映射

```python
from notion_client import APIResponseError

def handle_notion_error(error: APIResponseError):
    """处理 Notion API 错误"""
    if error.status == 401:
        raise FatalError("Invalid Notion token")

    elif error.status == 403:
        raise FatalError("Insufficient permissions")

    elif error.status == 404:
        raise NonRecoverableError("Page not found")

    elif error.status == 429:
        raise RecoverableError("Rate limited")

    elif error.status >= 500:
        raise RecoverableError(f"Server error: {error.status}")

    else:
        raise NonRecoverableError(f"API error: {error.message}")
```

---

## 📊 日志记录

### 日志级别使用

```python
import logging

# DEBUG: 详细的调试信息
logger.debug(f"Parsing file: {file_path}")
logger.debug(f"Found {len(wikilinks)} wikilinks")

# INFO: 正常流程信息
logger.info(f"Starting migration #{migration_id}")
logger.info(f"Created page: {page_title}")
logger.info(f"Uploaded {count} images")

# WARNING: 警告信息（可恢复）
logger.warning(f"Image not found: {image_path}, skipping")
logger.warning(f"Broken link: [[{target}]]")

# ERROR: 错误信息（文件失败）
logger.error(f"Failed to migrate {file_path}: {error}")
logger.error(f"Upload failed: {image_path}")

# CRITICAL: 致命错误（迁移中止）
logger.critical(f"Database connection lost")
logger.critical(f"Invalid configuration: {error}")
```

### 日志配置

```python
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(config):
    """配置日志系统"""
    # 创建 logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, config.logging.level))

    # 格式化器
    formatter = logging.Formatter(config.logging.format)

    # 控制台处理器
    if config.logging.console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # 文件处理器（带轮转）
    if config.logging.file_output:
        file_handler = RotatingFileHandler(
            config.logging.file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
```

---

## 🔍 错误收集和报告

### 错误收集器

```python
from dataclasses import dataclass, field
from typing import List
from datetime import datetime

@dataclass
class ErrorRecord:
    """错误记录"""
    timestamp: datetime
    file_path: str
    error_type: str
    error_message: str
    stack_trace: Optional[str] = None

class ErrorCollector:
    """错误收集器"""

    def __init__(self):
        self.errors: List[ErrorRecord] = []

    def record_error(
        self,
        file_path: str,
        error: Exception,
        error_type: str = "unknown"
    ):
        """记录错误"""
        import traceback

        self.errors.append(ErrorRecord(
            timestamp=datetime.now(),
            file_path=file_path,
            error_type=error_type,
            error_message=str(error),
            stack_trace=traceback.format_exc()
        ))

    def get_errors_by_type(self, error_type: str) -> List[ErrorRecord]:
        """按类型获取错误"""
        return [e for e in self.errors if e.error_type == error_type]

    def generate_report(self) -> Dict:
        """生成错误报告"""
        return {
            "total_errors": len(self.errors),
            "by_type": {
                "recoverable": len(self.get_errors_by_type("recoverable")),
                "non_recoverable": len(self.get_errors_by_type("non_recoverable")),
                "fatal": len(self.get_errors_by_type("fatal"))
            },
            "errors": [
                {
                    "timestamp": e.timestamp.isoformat(),
                    "file": e.file_path,
                    "type": e.error_type,
                    "message": e.error_message
                }
                for e in self.errors
            ]
        }
```

---

## 🛡️ 防御性编程

### 输入验证

```python
def validate_config(config: Config):
    """验证配置"""
    errors = config.validate()
    if errors:
        raise FatalError(f"Invalid configuration:\n" + "\n".join(errors))

def validate_file_path(file_path: str):
    """验证文件路径"""
    if not os.path.exists(file_path):
        raise NonRecoverableError(f"File not found: {file_path}")

    if not os.path.isfile(file_path):
        raise NonRecoverableError(f"Not a file: {file_path}")

def validate_notion_response(response: Dict):
    """验证 Notion API 响应"""
    if "id" not in response:
        raise NonRecoverableError("Invalid Notion response: missing 'id'")
```

### 资源清理

```python
from contextlib import contextmanager

@contextmanager
def safe_file_operation(file_path: str):
    """安全的文件操作"""
    f = None
    try:
        f = open(file_path, 'r', encoding='utf-8')
        yield f
    except Exception as e:
        logger.error(f"File operation failed: {e}")
        raise
    finally:
        if f:
            f.close()

# 使用示例
with safe_file_operation(file_path) as f:
    content = f.read()
```

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-31

"""
Notion API 客户端模块

职责：
- 封装 Notion API 调用
- 处理速率限制
- 实现重试机制
- 提供统一的错误处理
"""

from notion_client import Client, APIResponseError
from collections import deque
import time
from typing import List, Dict, Optional


class RateLimiter:
    """速率限制器"""

    def __init__(self, max_rps: int = 3):
        """
        初始化速率限制器

        Args:
            max_rps: 每秒最大请求数，默认 3（Notion API 限制）
        """
        self.max_rps = max_rps
        self.requests = deque()

    def acquire(self):
        """获取请求许可"""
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


class NotionClient:
    """Notion API 客户端"""

    def __init__(self, token: str, rate_limiter: Optional[RateLimiter] = None):
        """
        初始化 Notion 客户端

        Args:
            token: Notion Integration Token
            rate_limiter: 速率限制器，如果不提供则使用默认配置
        """
        self.client = Client(auth=token)
        self.token = token
        self.rate_limiter = rate_limiter or RateLimiter()

    def create_page(
        self,
        title: str,
        parent_id: str,
        properties: Optional[Dict] = None
    ) -> str:
        """
        创建页面

        Args:
            title: 页面标题
            parent_id: 父页面 ID
            properties: 额外的页面属性

        Returns:
            创建的页面 ID
        """
        self.rate_limiter.acquire()

        page_data = {
            "parent": {"page_id": parent_id},
            "properties": {
                "title": {
                    "title": [{"type": "text", "text": {"content": title}}]
                }
            }
        }

        if properties:
            page_data["properties"].update(properties)

        response = self._api_call_with_retry(
            self.client.pages.create,
            **page_data
        )

        return response["id"]

    def append_blocks(self, page_id: str, blocks: List[Dict]) -> None:
        """
        添加 blocks 到页面

        Args:
            page_id: 页面 ID
            blocks: Notion blocks 列表
        """
        self.rate_limiter.acquire()

        self._api_call_with_retry(
            self.client.blocks.children.append,
            block_id=page_id,
            children=blocks
        )

    def get_page(self, page_id: str) -> Dict:
        """
        获取页面信息

        Args:
            page_id: 页面 ID

        Returns:
            页面信息字典
        """
        self.rate_limiter.acquire()

        return self._api_call_with_retry(
            self.client.pages.retrieve,
            page_id=page_id
        )

    def delete_page(self, page_id: str) -> None:
        """
        删除页面

        Args:
            page_id: 页面 ID
        """
        self.rate_limiter.acquire()

        self._api_call_with_retry(
            self.client.blocks.delete,
            block_id=page_id
        )

    def query_child_pages(self, parent_id: str, title: str) -> Optional[str]:
        """
        查询父页面下是否存在指定标题的子页面

        Args:
            parent_id: 父页面 ID
            title: 要查找的页面标题

        Returns:
            如果找到返回页面 ID，否则返回 None
        """
        self.rate_limiter.acquire()

        try:
            # Query database or page children
            response = self._api_call_with_retry(
                self.client.blocks.children.list,
                block_id=parent_id
            )

            # Search for matching title in child pages
            for block in response.get("results", []):
                if block.get("type") == "child_page":
                    page_id = block.get("id")
                    # Get page details to check title
                    page_info = self.get_page(page_id)
                    page_title = ""
                    if "properties" in page_info and "title" in page_info["properties"]:
                        title_prop = page_info["properties"]["title"]
                        if "title" in title_prop and len(title_prop["title"]) > 0:
                            page_title = title_prop["title"][0].get("plain_text", "")

                    if page_title == title:
                        return page_id

            return None
        except Exception:
            return None

    def clear_page_content(self, page_id: str) -> None:
        """
        清空页面的所有内容块（保留页面本身）

        Args:
            page_id: 页面 ID
        """
        self.rate_limiter.acquire()

        try:
            # Get all blocks in the page
            response = self._api_call_with_retry(
                self.client.blocks.children.list,
                block_id=page_id
            )

            # Delete each block
            for block in response.get("results", []):
                block_id = block.get("id")
                self.rate_limiter.acquire()
                self._api_call_with_retry(
                    self.client.blocks.delete,
                    block_id=block_id
                )
        except Exception as e:
            # If clearing fails, log but don't fail the operation
            print(f"Warning: Failed to clear page content: {e}")

    def _api_call_with_retry(self, func, *args, max_retries: int = 3, **kwargs):
        """
        带重试的 API 调用

        Args:
            func: 要调用的 API 函数
            *args: 位置参数
            max_retries: 最大重试次数
            **kwargs: 关键字参数

        Returns:
            API 调用结果

        Raises:
            Exception: 超过最大重试次数后抛出异常
        """
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except APIResponseError as e:
                if e.status == 429:  # Rate limited
                    wait_time = 2 ** attempt
                    print(f"Rate limited, waiting {wait_time}s...")
                    time.sleep(wait_time)
                elif attempt == max_retries - 1:
                    raise
                else:
                    time.sleep(1)

        raise Exception(f"Failed after {max_retries} retries")

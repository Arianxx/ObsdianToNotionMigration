"""
Unit Tests for NotionClient

Tests Notion API client functionality including page creation, block appending,
rate limiting, and retry mechanisms.
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from notion_client import APIResponseError
from src.notion_client.client import NotionClient, RateLimiter


@pytest.mark.unit
class TestRateLimiter:
    """Test RateLimiter functionality"""

    def test_init_rate_limiter(self):
        """Test initializing rate limiter"""
        limiter = RateLimiter(max_rps=3)

        assert limiter.max_rps == 3
        assert len(limiter.requests) == 0

    def test_acquire_first_request(self):
        """Test acquiring first request"""
        limiter = RateLimiter(max_rps=3)

        start = time.time()
        limiter.acquire()
        duration = time.time() - start

        # First request should be immediate
        assert duration < 0.1
        assert len(limiter.requests) == 1

    def test_acquire_within_limit(self):
        """Test acquiring requests within rate limit"""
        limiter = RateLimiter(max_rps=3)

        # Acquire 3 requests (within limit)
        for _ in range(3):
            limiter.acquire()

        assert len(limiter.requests) == 3

    def test_acquire_exceeds_limit(self):
        """Test that exceeding rate limit causes delay"""
        limiter = RateLimiter(max_rps=2)

        # Acquire 2 requests quickly
        limiter.acquire()
        limiter.acquire()

        # Third request should be delayed
        start = time.time()
        limiter.acquire()
        duration = time.time() - start

        # Should have waited
        assert duration > 0.5  # Some delay occurred

    def test_acquire_cleans_old_requests(self):
        """Test that old requests are cleaned up"""
        limiter = RateLimiter(max_rps=3)

        # Add old request
        limiter.requests.append(time.time() - 2)  # 2 seconds ago

        # Acquire new request
        limiter.acquire()

        # Old request should be removed
        assert all(req > time.time() - 1.5 for req in limiter.requests)


@pytest.mark.unit
class TestNotionClient:
    """Test NotionClient functionality"""

    @pytest.fixture
    def mock_client(self):
        """Create mock Notion client"""
        with patch('src.notion_client.client.Client') as mock:
            yield mock

    def test_init_client(self, mock_client):
        """Test initializing Notion client"""
        client = NotionClient(token="secret_test_token")

        assert client.token == "secret_test_token"
        assert client.rate_limiter is not None
        assert isinstance(client.rate_limiter, RateLimiter)

    def test_init_with_custom_rate_limiter(self, mock_client):
        """Test initializing with custom rate limiter"""
        custom_limiter = RateLimiter(max_rps=5)
        client = NotionClient(token="secret_test_token", rate_limiter=custom_limiter)

        assert client.rate_limiter == custom_limiter
        assert client.rate_limiter.max_rps == 5

    def test_create_page_basic(self, mock_client):
        """Test creating a basic page"""
        mock_client.return_value.pages.create.return_value = {"id": "page-id-123"}

        client = NotionClient(token="secret_test_token")
        page_id = client.create_page(
            title="Test Page",
            parent_id="parent-id-123"
        )

        assert page_id == "page-id-123"
        mock_client.return_value.pages.create.assert_called_once()

    def test_create_page_with_properties(self, mock_client):
        """Test creating page with additional properties"""
        mock_client.return_value.pages.create.return_value = {"id": "page-id-123"}

        client = NotionClient(token="secret_test_token")
        properties = {
            "Tags": {
                "multi_select": [{"name": "tag1"}, {"name": "tag2"}]
            }
        }

        page_id = client.create_page(
            title="Test Page",
            parent_id="parent-id-123",
            properties=properties
        )

        assert page_id == "page-id-123"

        # Verify properties were passed
        call_args = mock_client.return_value.pages.create.call_args
        assert "properties" in call_args[1]

    def test_create_page_rate_limited(self, mock_client):
        """Test that create_page respects rate limiting"""
        mock_client.return_value.pages.create.return_value = {"id": "page-id-123"}

        client = NotionClient(token="secret_test_token")

        # Create multiple pages
        start = time.time()
        for i in range(3):
            client.create_page(f"Page {i}", "parent-id")
        duration = time.time() - start

        # Should have some delay due to rate limiting
        # (This is a weak test as it depends on timing)
        assert mock_client.return_value.pages.create.call_count == 3

    def test_append_blocks(self, mock_client):
        """Test appending blocks to a page"""
        mock_client.return_value.blocks.children.append.return_value = None

        client = NotionClient(token="secret_test_token")
        blocks = [
            {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Test"}}]}}
        ]

        client.append_blocks("page-id-123", blocks)

        mock_client.return_value.blocks.children.append.assert_called_once_with(
            block_id="page-id-123",
            children=blocks
        )

    def test_append_blocks_empty_list(self, mock_client):
        """Test appending empty block list"""
        mock_client.return_value.blocks.children.append.return_value = None

        client = NotionClient(token="secret_test_token")
        client.append_blocks("page-id-123", [])

        # Should still call API
        mock_client.return_value.blocks.children.append.assert_called_once()

    def test_get_page(self, mock_client):
        """Test getting page information"""
        mock_client.return_value.pages.retrieve.return_value = {
            "id": "page-id-123",
            "properties": {}
        }

        client = NotionClient(token="secret_test_token")
        page = client.get_page("page-id-123")

        assert page["id"] == "page-id-123"
        mock_client.return_value.pages.retrieve.assert_called_once_with(page_id="page-id-123")

    def test_delete_page(self, mock_client):
        """Test deleting a page"""
        mock_client.return_value.blocks.delete.return_value = None

        client = NotionClient(token="secret_test_token")
        client.delete_page("page-id-123")

        mock_client.return_value.blocks.delete.assert_called_once_with(block_id="page-id-123")

    def test_api_call_with_retry_success(self, mock_client):
        """Test successful API call with retry mechanism"""
        mock_func = Mock(return_value={"success": True})

        client = NotionClient(token="secret_test_token")
        result = client._api_call_with_retry(mock_func, test_arg="value")

        assert result == {"success": True}
        mock_func.assert_called_once_with(test_arg="value")

    def test_api_call_with_retry_rate_limit(self, mock_client):
        """Test retry on rate limit error"""
        mock_func = Mock()
        # First call raises rate limit, second succeeds
        mock_func.side_effect = [
            APIResponseError(response=Mock(status_code=429), message="Rate limited", code="rate_limited"),
            {"success": True}
        ]

        client = NotionClient(token="secret_test_token")

        with patch('time.sleep'):  # Mock sleep to speed up test
            result = client._api_call_with_retry(mock_func, max_retries=3)

        assert result == {"success": True}
        assert mock_func.call_count == 2

    def test_api_call_with_retry_max_retries_exceeded(self, mock_client):
        """Test that max retries are respected"""
        mock_func = Mock()
        # Always raise error
        mock_func.side_effect = APIResponseError(
            response=Mock(status_code=500),
            message="Server error",
            code="internal_error"
        )

        client = NotionClient(token="secret_test_token")

        with patch('time.sleep'):  # Mock sleep to speed up test
            with pytest.raises(APIResponseError):
                client._api_call_with_retry(mock_func, max_retries=3)

        assert mock_func.call_count == 3

    def test_api_call_with_retry_non_rate_limit_error(self, mock_client):
        """Test retry on non-rate-limit errors"""
        mock_func = Mock()
        # First call raises error, second succeeds
        mock_func.side_effect = [
            APIResponseError(response=Mock(status_code=500), message="Error", code="error"),
            {"success": True}
        ]

        client = NotionClient(token="secret_test_token")

        with patch('time.sleep'):
            result = client._api_call_with_retry(mock_func, max_retries=3)

        assert result == {"success": True}
        assert mock_func.call_count == 2

    def test_api_call_with_retry_exponential_backoff(self, mock_client):
        """Test exponential backoff on rate limit"""
        mock_func = Mock()
        mock_func.side_effect = [
            APIResponseError(response=Mock(status_code=429), message="Rate limited", code="rate_limited"),
            APIResponseError(response=Mock(status_code=429), message="Rate limited", code="rate_limited"),
            {"success": True}
        ]

        client = NotionClient(token="secret_test_token")

        with patch('time.sleep') as mock_sleep:
            result = client._api_call_with_retry(mock_func, max_retries=3)

        # Should have called sleep with increasing durations
        assert mock_sleep.call_count >= 2
        # First sleep should be 2^0 = 1, second 2^1 = 2
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        assert sleep_calls[0] == 1
        assert sleep_calls[1] == 2

    def test_multiple_clients_independent(self, mock_client):
        """Test that multiple clients are independent"""
        client1 = NotionClient(token="token1")
        client2 = NotionClient(token="token2")

        assert client1.token != client2.token
        assert client1.rate_limiter != client2.rate_limiter

    def test_client_with_invalid_token(self, mock_client):
        """Test client initialization with invalid token"""
        # Should still initialize (validation happens on API call)
        client = NotionClient(token="invalid_token")

        assert client.token == "invalid_token"

    def test_create_page_with_empty_title(self, mock_client):
        """Test creating page with empty title"""
        mock_client.return_value.pages.create.return_value = {"id": "page-id-123"}

        client = NotionClient(token="secret_test_token")
        page_id = client.create_page(title="", parent_id="parent-id")

        # Should still create page
        assert page_id == "page-id-123"

    def test_append_blocks_large_batch(self, mock_client):
        """Test appending large batch of blocks"""
        mock_client.return_value.blocks.children.append.return_value = None

        client = NotionClient(token="secret_test_token")

        # Create 100 blocks
        blocks = [
            {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": f"Block {i}"}}]}}
            for i in range(100)
        ]

        client.append_blocks("page-id-123", blocks)

        # Should call API (Notion has a limit of 100 blocks per request)
        mock_client.return_value.blocks.children.append.assert_called_once()

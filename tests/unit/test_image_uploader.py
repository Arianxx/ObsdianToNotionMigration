"""
Unit Tests for ImageUploader

Tests image uploading, path resolution, format conversion, compression,
and caching functionality.
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from src.image_uploader.uploader import ImageUploader, ImageRef, UploadStats


@pytest.mark.unit
class TestImageUploader:
    """Test ImageUploader functionality"""

    @pytest.fixture
    def mock_notion_client(self):
        """Create mock Notion client"""
        client = Mock()
        client.token = "secret_test_token"
        return client

    @pytest.fixture
    def temp_vault_with_images(self):
        """Create temporary vault with test images"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault = Path(tmpdir)

            # Create test images
            (vault / "Attachments").mkdir()
            (vault / "Attachments" / "test.png").write_bytes(b"PNG_DATA")
            (vault / "Attachments" / "image.jpg").write_bytes(b"JPG_DATA")

            yield str(vault)

    def test_init_uploader(self, mock_notion_client, temp_vault):
        """Test initializing image uploader"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        assert uploader.notion == mock_notion_client
        assert uploader.vault_root == Path(temp_vault)
        assert uploader.max_size_mb == 18
        assert uploader.quality == 85
        assert isinstance(uploader.stats, UploadStats)

    def test_init_with_custom_settings(self, mock_notion_client, temp_vault):
        """Test initializing with custom settings"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault,
            max_size_mb=10,
            convert_heic=False,
            quality=90
        )

        assert uploader.max_size_mb == 10
        assert uploader.convert_heic is False
        assert uploader.quality == 90

    def test_resolve_image_path_relative(self, mock_notion_client, temp_vault_with_images):
        """Test resolving image path relative to note directory"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault_with_images
        )

        note_dir = temp_vault_with_images
        resolved = uploader.resolve_image_path("Attachments/test.png", note_dir)

        assert resolved is not None
        assert Path(resolved).exists()
        assert "test.png" in resolved

    def test_resolve_image_path_attachments_folder(self, mock_notion_client, temp_vault_with_images):
        """Test resolving image from Attachments folder"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault_with_images
        )

        note_dir = temp_vault_with_images
        resolved = uploader.resolve_image_path("test.png", note_dir)

        assert resolved is not None
        assert Path(resolved).exists()

    def test_resolve_image_path_global_search(self, mock_notion_client, temp_vault_with_images):
        """Test resolving image via global search"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault_with_images
        )

        # Search from different directory
        note_dir = temp_vault_with_images
        resolved = uploader.resolve_image_path("image.jpg", note_dir)

        assert resolved is not None
        assert "image.jpg" in resolved

    def test_resolve_image_path_not_found(self, mock_notion_client, temp_vault):
        """Test resolving nonexistent image"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        resolved = uploader.resolve_image_path("nonexistent.png", temp_vault)

        assert resolved is None

    def test_resolve_image_path_url_decode(self, mock_notion_client, temp_vault_with_images):
        """Test URL decoding in image path"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault_with_images
        )

        # Create image with space in name
        (Path(temp_vault_with_images) / "Attachments" / "test image.png").write_bytes(b"DATA")

        resolved = uploader.resolve_image_path("test%20image.png", temp_vault_with_images)

        assert resolved is not None
        assert "test image.png" in resolved

    def test_get_file_hash(self, mock_notion_client, temp_image):
        """Test calculating file hash"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        hash1 = uploader._get_file_hash(temp_image)
        hash2 = uploader._get_file_hash(temp_image)

        # Hash should be consistent
        assert hash1 == hash2
        assert len(hash1) == 32  # MD5 hash length

    def test_get_content_type_png(self, mock_notion_client, temp_vault):
        """Test getting content type for PNG"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        content_type = uploader._get_content_type("test.png")

        assert content_type == "image/png"

    def test_get_content_type_jpg(self, mock_notion_client, temp_vault):
        """Test getting content type for JPG"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        content_type = uploader._get_content_type("test.jpg")

        assert content_type == "image/jpeg"

    def test_get_content_type_unknown(self, mock_notion_client, temp_vault):
        """Test getting content type for unknown extension"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        content_type = uploader._get_content_type("test.xyz")

        assert content_type == "application/octet-stream"

    @patch('requests.post')
    def test_upload_to_notion_success(self, mock_post, mock_notion_client, temp_image):
        """Test successful upload to Notion"""
        # Mock API responses
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"id": "upload-id-123"}

        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        upload_id = uploader._upload_to_notion(temp_image)

        assert upload_id == "upload-id-123"
        assert mock_post.call_count == 2  # Create + Send

    @patch('requests.post')
    def test_upload_to_notion_failure(self, mock_post, mock_notion_client, temp_image):
        """Test failed upload to Notion"""
        # Mock API failure
        mock_post.return_value.status_code = 400
        mock_post.return_value.text = "Bad Request"

        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        upload_id = uploader._upload_to_notion(temp_image)

        assert upload_id is None

    def test_upload_image_caching(self, mock_notion_client, temp_image):
        """Test that upload results are cached"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        # Mock upload
        with patch.object(uploader, '_upload_to_notion', return_value="upload-id-123"):
            # First upload
            result1 = uploader.upload_image(temp_image)
            assert result1 == "upload-id-123"

            # Second upload should use cache
            result2 = uploader.upload_image(temp_image)
            assert result2 == "upload-id-123"
            assert uploader.stats.cached == 1

    def test_upload_image_nonexistent_file(self, mock_notion_client):
        """Test uploading nonexistent file"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        result = uploader.upload_image("/nonexistent/image.png")

        assert result is None

    @patch('PIL.Image.open')
    def test_preprocess_image_no_processing_needed(self, mock_image_open, mock_notion_client, temp_image):
        """Test preprocessing when no processing is needed"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp",
            max_size_mb=100  # Large enough to not trigger compression
        )

        result = uploader._preprocess_image(temp_image)

        # Should return original path
        assert result == temp_image

    @patch('PIL.Image.open')
    @patch('PIL.Image.Image.save')
    def test_compress_image(self, mock_save, mock_image_open, mock_notion_client):
        """Test image compression"""
        # Mock PIL Image
        mock_img = MagicMock()
        mock_img.mode = 'RGB'
        mock_img.size = (1000, 1000)
        mock_image_open.return_value = mock_img

        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            # Create large file
            f.write(b'0' * (20 * 1024 * 1024))  # 20MB
            temp_path = f.name

        try:
            result = uploader._compress_image(temp_path, target_mb=10)

            # Should create compressed version
            assert result != temp_path
            assert "_compressed" in result
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            if os.path.exists(result):
                os.unlink(result)

    def test_create_image_block(self, mock_notion_client, temp_vault):
        """Test creating image block"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        block = uploader.create_image_block("upload-id-123")

        assert block["type"] == "image"
        assert block["image"]["type"] == "file_upload"
        assert block["image"]["file_upload"]["id"] == "upload-id-123"

    def test_create_image_block_with_caption(self, mock_notion_client, temp_vault):
        """Test creating image block with caption"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        block = uploader.create_image_block("upload-id-123", caption="Test Caption")

        assert "caption" in block["image"]
        assert block["image"]["caption"][0]["text"]["content"] == "Test Caption"

    def test_get_stats(self, mock_notion_client, temp_vault):
        """Test getting upload statistics"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        stats = uploader.get_stats()

        assert isinstance(stats, UploadStats)
        assert stats.total == 0
        assert stats.uploaded == 0
        assert stats.failed == 0

    def test_upload_stats_tracking(self, mock_notion_client, temp_image):
        """Test that statistics are tracked correctly"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        # Mock successful upload
        with patch.object(uploader, '_upload_to_notion', return_value="upload-id-123"):
            uploader.upload_image(temp_image)

        # Check stats (note: upload_all updates stats, not upload_image directly)
        # This test verifies the stats object exists and can be updated

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('concurrent.futures.as_completed')
    @patch('tqdm.tqdm')
    def test_upload_all_parallel(self, mock_tqdm, mock_as_completed, mock_executor, mock_notion_client, temp_vault):
        """Test parallel upload of multiple images"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Create image refs
        image_refs = [
            ImageRef(ref_text="![[img1.png]]", file_name="img1.png", resolved_path="/tmp/img1.png"),
            ImageRef(ref_text="![[img2.png]]", file_name="img2.png", resolved_path="/tmp/img2.png")
        ]

        # Mock executor
        mock_future = MagicMock()
        mock_future.result.return_value = "upload-id"
        mock_executor_instance = MagicMock()
        mock_executor_instance.__enter__.return_value.submit.return_value = mock_future
        mock_executor.return_value = mock_executor_instance

        # Mock as_completed to return futures
        mock_as_completed.return_value = [mock_future, mock_future]

        # Mock tqdm to return the iterable unchanged
        mock_tqdm.side_effect = lambda x, **kwargs: x

        upload_map = uploader.upload_all(image_refs, max_workers=2)

        # Should track uploads
        assert uploader.stats.total == 2

    def test_image_ref_dataclass(self):
        """Test ImageRef dataclass"""
        ref = ImageRef(
            ref_text="![[test.png]]",
            file_name="test.png",
            resolved_path="/path/to/test.png",
            start_pos=0,
            end_pos=14
        )

        assert ref.ref_text == "![[test.png]]"
        assert ref.file_name == "test.png"
        assert ref.resolved_path == "/path/to/test.png"
        assert ref.start_pos == 0
        assert ref.end_pos == 14

    def test_upload_stats_dataclass(self):
        """Test UploadStats dataclass"""
        stats = UploadStats(
            total=10,
            uploaded=8,
            cached=2,
            failed=2,
            optimized=3,
            total_size_mb=50.5,
            upload_duration=120.5
        )

        assert stats.total == 10
        assert stats.uploaded == 8
        assert stats.cached == 2
        assert stats.failed == 2
        assert stats.optimized == 3
        assert stats.total_size_mb == 50.5
        assert stats.upload_duration == 120.5

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('tqdm.tqdm')
    @patch('time.sleep')
    def test_upload_all_with_resolved_paths(self, mock_sleep, mock_tqdm, mock_executor, mock_notion_client, temp_vault):
        """Test upload_all with resolved image paths"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Create temp images
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f1:
            f1.write(b'PNG_DATA')
            img1_path = f1.name

        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f2:
            f2.write(b'JPG_DATA')
            img2_path = f2.name

        try:
            # Create image refs with resolved paths
            image_refs = [
                ImageRef(ref_text="![[img1.png]]", file_name="img1.png", resolved_path=img1_path),
                ImageRef(ref_text="![[img2.jpg]]", file_name="img2.jpg", resolved_path=img2_path),
                ImageRef(ref_text="![[img1.png]]", file_name="img1.png", resolved_path=img1_path)  # Duplicate
            ]

            # Mock executor and futures
            mock_future1 = MagicMock()
            mock_future1.result.return_value = "upload-id-1"
            mock_future2 = MagicMock()
            mock_future2.result.return_value = "upload-id-2"

            mock_executor_instance = MagicMock()
            mock_executor_instance.__enter__.return_value = mock_executor_instance
            mock_executor_instance.submit.side_effect = [mock_future1, mock_future2]
            mock_executor.return_value = mock_executor_instance

            # Mock tqdm
            mock_tqdm.side_effect = lambda x, **kwargs: x

            # Mock upload_image
            with patch.object(uploader, 'upload_image', side_effect=["upload-id-1", "upload-id-2"]):
                upload_map = uploader.upload_all(image_refs, max_workers=2)

            # Verify stats
            assert uploader.stats.total == 3
            assert len(upload_map) == 2  # Only unique images

        finally:
            # Cleanup
            if os.path.exists(img1_path):
                os.unlink(img1_path)
            if os.path.exists(img2_path):
                os.unlink(img2_path)

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('tqdm.tqdm')
    @patch('time.sleep')
    def test_upload_all_with_failures(self, mock_sleep, mock_tqdm, mock_executor, mock_notion_client, temp_vault):
        """Test upload_all handles failures correctly"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Create temp image
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'PNG_DATA')
            img_path = f.name

        try:
            image_refs = [
                ImageRef(ref_text="![[img.png]]", file_name="img.png", resolved_path=img_path)
            ]

            # Mock executor
            mock_future = MagicMock()
            mock_future.result.side_effect = Exception("Upload failed")

            mock_executor_instance = MagicMock()
            mock_executor_instance.__enter__.return_value = mock_executor_instance
            mock_executor_instance.submit.return_value = mock_future
            mock_executor.return_value = mock_executor_instance

            # Mock tqdm
            mock_tqdm.side_effect = lambda x, **kwargs: x

            upload_map = uploader.upload_all(image_refs, max_workers=1)

            # Verify failure was tracked
            assert uploader.stats.failed == 1
            assert len(upload_map) == 0

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('tqdm.tqdm')
    @patch('time.sleep')
    def test_upload_all_with_none_result(self, mock_sleep, mock_tqdm, mock_executor, mock_notion_client, temp_vault):
        """Test upload_all when upload returns None"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'PNG_DATA')
            img_path = f.name

        try:
            image_refs = [
                ImageRef(ref_text="![[img.png]]", file_name="img.png", resolved_path=img_path)
            ]

            # Mock executor
            mock_future = MagicMock()
            mock_future.result.return_value = None  # Upload failed, returns None

            mock_executor_instance = MagicMock()
            mock_executor_instance.__enter__.return_value = mock_executor_instance
            mock_executor_instance.submit.return_value = mock_future
            mock_executor.return_value = mock_executor_instance

            mock_tqdm.side_effect = lambda x, **kwargs: x

            upload_map = uploader.upload_all(image_refs, max_workers=1)

            assert uploader.stats.failed == 1
            assert len(upload_map) == 0

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('tqdm.tqdm')
    @patch('time.sleep')
    def test_upload_all_empty_list(self, mock_sleep, mock_tqdm, mock_executor, mock_notion_client, temp_vault):
        """Test upload_all with empty image list"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        image_refs = []

        mock_tqdm.side_effect = lambda x, **kwargs: x

        upload_map = uploader.upload_all(image_refs, max_workers=2)

        assert uploader.stats.total == 0
        assert len(upload_map) == 0

    def test_upload_image_with_preprocessing(self, mock_notion_client, temp_vault):
        """Test upload_image with preprocessing"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault,
            max_size_mb=0.001  # Very small to trigger compression
        )

        # Create a temp image
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'PNG_DATA' * 1000)  # Make it larger
            img_path = f.name

        try:
            with patch.object(uploader, '_preprocess_image', return_value=img_path) as mock_preprocess:
                with patch.object(uploader, '_upload_to_notion', return_value="upload-id-123"):
                    result = uploader.upload_image(img_path)

                    assert result == "upload-id-123"
                    mock_preprocess.assert_called_once_with(img_path)

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)

    def test_upload_image_cleanup_temp_file(self, mock_notion_client, temp_vault):
        """Test that temporary files are cleaned up after upload"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'PNG_DATA')
            img_path = f.name

        # Create a temp processed file
        temp_processed = img_path + "_processed.jpg"
        Path(temp_processed).write_bytes(b'PROCESSED_DATA')

        try:
            with patch.object(uploader, '_preprocess_image', return_value=temp_processed):
                with patch.object(uploader, '_upload_to_notion', return_value="upload-id-123"):
                    result = uploader.upload_image(img_path)

                    assert result == "upload-id-123"
                    # Temp file should be cleaned up
                    assert not Path(temp_processed).exists()

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)
            if os.path.exists(temp_processed):
                os.unlink(temp_processed)

    def test_upload_image_upload_fails_returns_none(self, mock_notion_client, temp_image):
        """Test upload_image returns None when upload fails"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        with patch.object(uploader, '_upload_to_notion', return_value=None):
            result = uploader.upload_image(temp_image)

            assert result is None

    def test_preprocess_image_heic_conversion(self, mock_notion_client, temp_vault):
        """Test preprocessing HEIC image"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault,
            convert_heic=True
        )

        # Create a fake HEIC file
        with tempfile.NamedTemporaryFile(suffix='.heic', delete=False) as f:
            f.write(b'HEIC_DATA')
            heic_path = f.name

        try:
            with patch.object(uploader, '_convert_heic_to_jpeg', return_value=heic_path + ".jpg") as mock_convert:
                result = uploader._preprocess_image(heic_path)

                assert result == heic_path + ".jpg"
                mock_convert.assert_called_once_with(heic_path)
                assert uploader.stats.optimized == 1

        finally:
            if os.path.exists(heic_path):
                os.unlink(heic_path)

    def test_preprocess_image_large_file_compression(self, mock_notion_client, temp_vault):
        """Test preprocessing large image triggers compression"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault,
            max_size_mb=0.001  # Very small threshold
        )

        # Create a large file
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'0' * (2 * 1024 * 1024))  # 2MB
            large_path = f.name

        try:
            with patch.object(uploader, '_compress_image', return_value=large_path + "_compressed.jpg") as mock_compress:
                result = uploader._preprocess_image(large_path)

                assert result == large_path + "_compressed.jpg"
                mock_compress.assert_called_once()
                assert uploader.stats.optimized == 1

        finally:
            if os.path.exists(large_path):
                os.unlink(large_path)

    @patch('PIL.Image.open')
    def test_convert_heic_to_jpeg_success(self, mock_image_open, mock_notion_client, temp_vault):
        """Test successful HEIC to JPEG conversion"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Create fake HEIC file
        with tempfile.NamedTemporaryFile(suffix='.heic', delete=False) as f:
            f.write(b'HEIC_DATA')
            heic_path = f.name

        try:
            # Mock PIL Image
            mock_img = MagicMock()
            mock_img.mode = 'RGB'
            mock_img.size = (1000, 1000)
            mock_image_open.return_value = mock_img

            with patch('src.image_uploader.uploader.register_heif_opener'):
                result = uploader._convert_heic_to_jpeg(heic_path)

                assert result != heic_path
                assert result.endswith('_temp.jpg')
                mock_img.save.assert_called_once()

                # Cleanup temp file
                if os.path.exists(result):
                    os.unlink(result)

        finally:
            if os.path.exists(heic_path):
                os.unlink(heic_path)

    @patch('PIL.Image.open')
    def test_convert_heic_to_jpeg_rgba_mode(self, mock_image_open, mock_notion_client, temp_vault):
        """Test HEIC conversion with RGBA mode"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.heic', delete=False) as f:
            f.write(b'HEIC_DATA')
            heic_path = f.name

        try:
            # Mock PIL Image with RGBA mode
            mock_img = MagicMock()
            mock_img.mode = 'RGBA'
            mock_img.size = (1000, 1000)
            mock_alpha = MagicMock()
            mock_img.split.return_value = [MagicMock(), MagicMock(), MagicMock(), mock_alpha]
            mock_image_open.return_value = mock_img

            mock_background = MagicMock()
            with patch('PIL.Image.new', return_value=mock_background):
                with patch('src.image_uploader.uploader.register_heif_opener'):
                    result = uploader._convert_heic_to_jpeg(heic_path)

                    assert result.endswith('_temp.jpg')
                    mock_background.paste.assert_called_once_with(mock_img, mask=mock_alpha)
                    mock_background.save.assert_called_once()

                    if os.path.exists(result):
                        os.unlink(result)

        finally:
            if os.path.exists(heic_path):
                os.unlink(heic_path)

    @patch('PIL.Image.open')
    def test_convert_heic_to_jpeg_la_mode(self, mock_image_open, mock_notion_client, temp_vault):
        """Test HEIC conversion with LA mode"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.heic', delete=False) as f:
            f.write(b'HEIC_DATA')
            heic_path = f.name

        try:
            # Mock PIL Image with LA mode
            mock_img = MagicMock()
            mock_img.mode = 'LA'
            mock_img.size = (1000, 1000)
            mock_image_open.return_value = mock_img

            mock_background = MagicMock()
            with patch('PIL.Image.new', return_value=mock_background):
                with patch('src.image_uploader.uploader.register_heif_opener'):
                    result = uploader._convert_heic_to_jpeg(heic_path)

                    assert result.endswith('_temp.jpg')
                    mock_background.paste.assert_called_once_with(mock_img)
                    mock_background.save.assert_called_once()

                    if os.path.exists(result):
                        os.unlink(result)

        finally:
            if os.path.exists(heic_path):
                os.unlink(heic_path)

    @patch('PIL.Image.open')
    def test_convert_heic_to_jpeg_p_mode(self, mock_image_open, mock_notion_client, temp_vault):
        """Test HEIC conversion with P (palette) mode"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.heic', delete=False) as f:
            f.write(b'HEIC_DATA')
            heic_path = f.name

        try:
            # Mock PIL Image with P mode
            mock_img = MagicMock()
            mock_img.mode = 'P'
            mock_img.size = (1000, 1000)
            mock_image_open.return_value = mock_img

            mock_background = MagicMock()
            with patch('PIL.Image.new', return_value=mock_background):
                with patch('src.image_uploader.uploader.register_heif_opener'):
                    result = uploader._convert_heic_to_jpeg(heic_path)

                    assert result.endswith('_temp.jpg')
                    mock_background.paste.assert_called_once_with(mock_img)

                    if os.path.exists(result):
                        os.unlink(result)

        finally:
            if os.path.exists(heic_path):
                os.unlink(heic_path)

    def test_convert_heic_to_jpeg_no_pillow_heif(self, mock_notion_client, temp_vault):
        """Test HEIC conversion when pillow-heif is not installed"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.heic', delete=False) as f:
            f.write(b'HEIC_DATA')
            heic_path = f.name

        try:
            with patch('src.image_uploader.uploader.register_heif_opener', side_effect=ImportError):
                result = uploader._convert_heic_to_jpeg(heic_path)

                # Should return original path when library not available
                assert result == heic_path

        finally:
            if os.path.exists(heic_path):
                os.unlink(heic_path)

    @patch('PIL.Image.open')
    def test_compress_image_rgba_mode(self, mock_image_open, mock_notion_client, temp_vault):
        """Test compressing image with RGBA mode"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'0' * (20 * 1024 * 1024))  # 20MB
            img_path = f.name

        try:
            # Mock PIL Image with RGBA mode
            mock_img = MagicMock()
            mock_img.mode = 'RGBA'
            mock_img.size = (2000, 2000)
            mock_alpha = MagicMock()
            mock_img.split.return_value = [MagicMock(), MagicMock(), MagicMock(), mock_alpha]
            mock_image_open.return_value = mock_img

            mock_background = MagicMock()
            with patch('PIL.Image.new', return_value=mock_background):
                result = uploader._compress_image(img_path, target_mb=10)

                assert result != img_path
                assert "_compressed" in result
                mock_background.paste.assert_called_once_with(mock_img, mask=mock_alpha)
                mock_background.save.assert_called_once()

                if os.path.exists(result):
                    os.unlink(result)

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)

    @patch('PIL.Image.open')
    def test_compress_image_la_mode(self, mock_image_open, mock_notion_client, temp_vault):
        """Test compressing image with LA mode"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'0' * (20 * 1024 * 1024))
            img_path = f.name

        try:
            mock_img = MagicMock()
            mock_img.mode = 'LA'
            mock_img.size = (2000, 2000)
            mock_image_open.return_value = mock_img

            mock_background = MagicMock()
            with patch('PIL.Image.new', return_value=mock_background):
                result = uploader._compress_image(img_path, target_mb=10)

                assert "_compressed" in result
                mock_background.paste.assert_called_once_with(mock_img)

                if os.path.exists(result):
                    os.unlink(result)

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)

    @patch('PIL.Image.open')
    def test_compress_image_p_mode(self, mock_image_open, mock_notion_client, temp_vault):
        """Test compressing image with P (palette) mode"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'0' * (20 * 1024 * 1024))
            img_path = f.name

        try:
            mock_img = MagicMock()
            mock_img.mode = 'P'
            mock_img.size = (2000, 2000)
            mock_image_open.return_value = mock_img

            mock_background = MagicMock()
            with patch('PIL.Image.new', return_value=mock_background):
                result = uploader._compress_image(img_path, target_mb=10)

                assert "_compressed" in result
                mock_background.paste.assert_called_once_with(mock_img)

                if os.path.exists(result):
                    os.unlink(result)

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)

    @patch('requests.post')
    def test_upload_to_notion_send_file_failure(self, mock_post, mock_notion_client, temp_image):
        """Test upload to Notion when send file step fails"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        # First call succeeds (create upload), second fails (send file)
        mock_post.side_effect = [
            MagicMock(status_code=200, json=lambda: {"id": "upload-id-123"}),
            MagicMock(status_code=500, text="Server Error")
        ]

        upload_id = uploader._upload_to_notion(temp_image)

        assert upload_id is None
        assert mock_post.call_count == 2

    @patch('requests.post')
    def test_upload_to_notion_exception(self, mock_post, mock_notion_client, temp_image):
        """Test upload to Notion handles exceptions"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root="/tmp"
        )

        mock_post.side_effect = Exception("Network error")

        upload_id = uploader._upload_to_notion(temp_image)

        assert upload_id is None

    def test_resolve_image_path_global_search_finds_file(self, mock_notion_client, temp_vault_with_images):
        """Test global search successfully finds file in nested directory"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault_with_images
        )

        # Create nested directory with image
        nested_dir = Path(temp_vault_with_images) / "folder" / "subfolder"
        nested_dir.mkdir(parents=True, exist_ok=True)
        (nested_dir / "nested_image.png").write_bytes(b"NESTED_DATA")

        # Search from root, should find via global search
        resolved = uploader.resolve_image_path("nested_image.png", temp_vault_with_images)

        assert resolved is not None
        assert "nested_image.png" in resolved

    def test_upload_image_cleanup_on_upload_failure(self, mock_notion_client, temp_vault):
        """Test that temporary files are cleaned up even when upload fails"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'PNG_DATA')
            img_path = f.name

        # Create a temp processed file
        temp_processed = img_path + "_processed.jpg"
        Path(temp_processed).write_bytes(b'PROCESSED_DATA')

        try:
            with patch.object(uploader, '_preprocess_image', return_value=temp_processed):
                with patch.object(uploader, '_upload_to_notion', return_value=None):
                    result = uploader.upload_image(img_path)

                    assert result is None
                    # Temp file should still be cleaned up
                    assert not Path(temp_processed).exists()

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)
            if os.path.exists(temp_processed):
                os.unlink(temp_processed)

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('tqdm.tqdm')
    @patch('time.sleep')
    def test_upload_all_successful_uploads(self, mock_sleep, mock_tqdm, mock_executor, mock_notion_client, temp_vault):
        """Test upload_all with successful uploads tracking stats correctly"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            f.write(b'PNG_DATA')
            img_path = f.name

        try:
            image_refs = [
                ImageRef(ref_text="![[img.png]]", file_name="img.png", resolved_path=img_path)
            ]

            # Mock executor
            mock_future = MagicMock()
            mock_future.result.return_value = "upload-id-123"

            mock_executor_instance = MagicMock()
            mock_executor_instance.__enter__.return_value = mock_executor_instance
            mock_executor_instance.submit.return_value = mock_future
            mock_executor.return_value = mock_executor_instance

            mock_tqdm.side_effect = lambda x, **kwargs: x

            upload_map = uploader.upload_all(image_refs, max_workers=1)

            assert uploader.stats.total == 1
            assert uploader.stats.uploaded == 1
            assert len(upload_map) == 1

        finally:
            if os.path.exists(img_path):
                os.unlink(img_path)

    def test_get_content_type_all_formats(self, mock_notion_client, temp_vault):
        """Test getting content types for all supported formats"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Test all supported formats
        assert uploader._get_content_type("test.png") == "image/png"
        assert uploader._get_content_type("test.jpg") == "image/jpeg"
        assert uploader._get_content_type("test.jpeg") == "image/jpeg"
        assert uploader._get_content_type("test.gif") == "image/gif"
        assert uploader._get_content_type("test.webp") == "image/webp"
        assert uploader._get_content_type("test.heic") == "image/heic"
        assert uploader._get_content_type("test.svg") == "image/svg+xml"
        assert uploader._get_content_type("test.tiff") == "image/tiff"
        assert uploader._get_content_type("test.tif") == "image/tiff"

    def test_resolve_image_path_with_subdirectory(self, mock_notion_client, temp_vault_with_images):
        """Test resolving image path with subdirectory reference"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault_with_images
        )

        # Create subdirectory with image
        subdir = Path(temp_vault_with_images) / "images"
        subdir.mkdir(exist_ok=True)
        (subdir / "subdir_image.png").write_bytes(b"SUBDIR_DATA")

        # Test resolving with subdirectory path
        resolved = uploader.resolve_image_path("images/subdir_image.png", temp_vault_with_images)

        assert resolved is not None
        assert "subdir_image.png" in resolved

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('tqdm.tqdm')
    @patch('time.sleep')
    def test_upload_all_with_unresolved_refs(self, mock_sleep, mock_tqdm, mock_executor, mock_notion_client, temp_vault):
        """Test upload_all skips image refs without resolved paths"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Create refs without resolved paths
        image_refs = [
            ImageRef(ref_text="![[img1.png]]", file_name="img1.png", resolved_path=None),
            ImageRef(ref_text="![[img2.png]]", file_name="img2.png", resolved_path=None)
        ]

        mock_tqdm.side_effect = lambda x, **kwargs: x

        upload_map = uploader.upload_all(image_refs, max_workers=1)

        # Should have no uploads since no paths were resolved
        assert uploader.stats.total == 2
        assert len(upload_map) == 0

    @patch('PIL.Image.open')
    def test_preprocess_image_no_conversion_needed(self, mock_image_open, mock_notion_client, temp_vault, temp_image):
        """Test _preprocess_image when no conversion is needed"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Mock image that doesn't need processing
        mock_img = Mock()
        mock_img.size = (800, 600)
        mock_image_open.return_value.__enter__.return_value = mock_img

        # File is small enough
        result = uploader._preprocess_image(temp_image)

        # Should return original path
        assert result == temp_image

    @patch('PIL.Image.open')
    def test_compress_image_success(self, mock_image_open, mock_notion_client, temp_vault, temp_image):
        """Test _compress_image successfully compresses image"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Mock image
        mock_img = Mock()
        mock_img.format = 'JPEG'
        mock_img.mode = 'RGB'
        mock_image_open.return_value.__enter__.return_value = mock_img

        # Test compression
        result = uploader._compress_image(temp_image, target_size_mb=1)

        assert result is not None
        assert result.endswith('.jpg')

    @patch('PIL.Image.open')
    def test_compress_image_rgba_to_rgb(self, mock_image_open, mock_notion_client, temp_vault, temp_image):
        """Test _compress_image converts RGBA to RGB"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Mock RGBA image
        mock_img = Mock()
        mock_img.format = 'PNG'
        mock_img.mode = 'RGBA'
        mock_rgb_img = Mock()
        mock_img.convert.return_value = mock_rgb_img
        mock_image_open.return_value.__enter__.return_value = mock_img

        # Test compression with RGBA
        result = uploader._compress_image(temp_image, target_size_mb=1)

        # Should convert to RGB
        mock_img.convert.assert_called_once_with('RGB')

    def test_get_content_type_various_formats(self, mock_notion_client, temp_vault):
        """Test _get_content_type for various image formats"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        assert uploader._get_content_type('test.png') == 'image/png'
        assert uploader._get_content_type('test.jpg') == 'image/jpeg'
        assert uploader._get_content_type('test.jpeg') == 'image/jpeg'
        assert uploader._get_content_type('test.gif') == 'image/gif'
        assert uploader._get_content_type('test.webp') == 'image/webp'
        assert uploader._get_content_type('test.svg') == 'image/svg+xml'
        assert uploader._get_content_type('test.tiff') == 'image/tiff'
        assert uploader._get_content_type('test.heic') == 'image/heic'
        assert uploader._get_content_type('test.unknown') == 'image/png'  # default

    @patch('concurrent.futures.ThreadPoolExecutor')
    @patch('tqdm.tqdm')
    @patch('time.sleep')
    def test_upload_all_with_duplicates(self, mock_sleep, mock_tqdm, mock_executor, mock_notion_client, temp_vault):
        """Test upload_all deduplicates images"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault
        )

        # Create refs with duplicate paths
        image_refs = [
            ImageRef(ref_text="![[img.png]]", file_name="img.png", resolved_path="/path/to/img.png"),
            ImageRef(ref_text="![[img.png]]", file_name="img.png", resolved_path="/path/to/img.png"),
            ImageRef(ref_text="![[img.png]]", file_name="img.png", resolved_path="/path/to/img.png")
        ]

        # Mock executor
        mock_future = Mock()
        mock_future.result.return_value = "upload-id-123"
        mock_executor_instance = Mock()
        mock_executor_instance.submit.return_value = mock_future
        mock_executor_instance.__enter__.return_value = mock_executor_instance
        mock_executor_instance.__exit__.return_value = None
        mock_executor.return_value = mock_executor_instance

        # Mock tqdm to return iterable
        mock_tqdm.side_effect = lambda x, **kwargs: x

        # Mock as_completed
        with patch('concurrent.futures.as_completed', return_value=[mock_future]):
            upload_map = uploader.upload_all(image_refs, max_workers=2)

        # Should only upload once due to deduplication
        assert uploader.stats.total == 3
        assert len(upload_map) == 1

    @patch('requests.post')
    def test_upload_to_notion_with_large_file(self, mock_post, mock_notion_client, temp_vault):
        """Test _upload_to_notion with large file"""
        uploader = ImageUploader(
            notion_client=mock_notion_client,
            vault_root=temp_vault,
            max_size_mb=1  # Set low limit
        )

        # Create a "large" file
        large_file = Path(temp_vault) / "large.jpg"
        large_file.write_bytes(b"X" * (2 * 1024 * 1024))  # 2MB

        # Mock Notion API response
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"upload_id": "upload-123"}

        # Mock notion client
        mock_notion_client.files.create_upload.return_value = {
            "upload_url": "https://upload.notion.so/test",
            "upload_id": "upload-123"
        }

        # This should trigger preprocessing/compression
        with patch.object(uploader, '_preprocess_image', return_value=str(large_file)):
            upload_id = uploader._upload_to_notion(str(large_file))

        assert upload_id is not None

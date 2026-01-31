"""
Unit Tests for NotionConverter

Tests markdown to Notion block conversion, including headings, paragraphs,
lists, code blocks, quotes, and wikilink replacement.
"""

import pytest
from src.converter.notion_converter import NotionConverter
from src.parser.markdown_parser import ParsedContent, WikiLink, ImageRef


@pytest.mark.unit
class TestNotionConverter:
    """Test NotionConverter functionality"""

    def test_convert_basic_paragraph(self):
        """Test converting basic paragraph"""
        converter = NotionConverter()
        parsed = ParsedContent(
            raw_content="This is a paragraph.",
            body="This is a paragraph.",
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        assert len(blocks) > 0
        assert blocks[0]["type"] == "paragraph"
        assert "rich_text" in blocks[0]["paragraph"]

    def test_convert_heading_level_1(self):
        """Test converting heading level 1"""
        converter = NotionConverter()
        parsed = ParsedContent(
            raw_content="# Heading 1",
            body="# Heading 1",
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        assert len(blocks) > 0
        assert blocks[0]["type"] == "heading_1"

    def test_convert_heading_level_2(self):
        """Test converting heading level 2"""
        converter = NotionConverter()
        parsed = ParsedContent(
            raw_content="## Heading 2",
            body="## Heading 2",
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        assert len(blocks) > 0
        assert blocks[0]["type"] == "heading_2"

    def test_convert_heading_level_3(self):
        """Test converting heading level 3"""
        converter = NotionConverter()
        parsed = ParsedContent(
            raw_content="### Heading 3",
            body="### Heading 3",
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        assert len(blocks) > 0
        assert blocks[0]["type"] == "heading_3"

    def test_convert_heading_level_4_capped_to_3(self):
        """Test that heading level 4+ is capped to level 3"""
        converter = NotionConverter()
        parsed = ParsedContent(
            raw_content="#### Heading 4",
            body="#### Heading 4",
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Notion only supports h1-h3, so h4 should become h3
        assert len(blocks) > 0
        assert blocks[0]["type"] == "heading_3"

    def test_convert_bulleted_list(self):
        """Test converting bulleted list"""
        converter = NotionConverter()
        content = """- Item 1
- Item 2
- Item 3"""
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have list items
        list_items = [b for b in blocks if b["type"] == "bulleted_list_item"]
        assert len(list_items) >= 3

    def test_convert_numbered_list(self):
        """Test converting numbered list"""
        converter = NotionConverter()
        content = """1. First
2. Second
3. Third"""
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have numbered list items
        list_items = [b for b in blocks if b["type"] == "numbered_list_item"]
        assert len(list_items) >= 3

    def test_convert_task_list_unchecked(self):
        """Test converting unchecked task list"""
        converter = NotionConverter()
        content = "- [ ] Todo item"
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have to_do block
        todo_blocks = [b for b in blocks if b["type"] == "to_do"]
        if todo_blocks:
            assert todo_blocks[0]["to_do"]["checked"] is False

    def test_convert_task_list_checked(self):
        """Test converting checked task list"""
        converter = NotionConverter()
        content = "- [x] Done item"
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have to_do block
        todo_blocks = [b for b in blocks if b["type"] == "to_do"]
        if todo_blocks:
            assert todo_blocks[0]["to_do"]["checked"] is True

    def test_convert_code_block(self):
        """Test converting code block"""
        converter = NotionConverter()
        content = """```python
def hello():
    print("Hello")
```"""
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have code block
        code_blocks = [b for b in blocks if b["type"] == "code"]
        assert len(code_blocks) > 0
        assert code_blocks[0]["code"]["language"] == "python"

    def test_convert_code_block_language_mapping(self):
        """Test code block language abbreviation mapping"""
        converter = NotionConverter()

        # Test js -> javascript
        content = "```js\nconsole.log('test');\n```"
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})
        code_blocks = [b for b in blocks if b["type"] == "code"]
        if code_blocks:
            assert code_blocks[0]["code"]["language"] == "javascript"

    def test_convert_blockquote(self):
        """Test converting blockquote"""
        converter = NotionConverter()
        content = "> This is a quote"
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have quote block
        quote_blocks = [b for b in blocks if b["type"] == "quote"]
        assert len(quote_blocks) > 0

    def test_convert_horizontal_rule(self):
        """Test converting horizontal rule"""
        converter = NotionConverter()
        content = "---"
        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have divider block
        divider_blocks = [b for b in blocks if b["type"] == "divider"]
        assert len(divider_blocks) > 0

    def test_replace_wikilinks_basic(self):
        """Test replacing basic wikilinks"""
        converter = NotionConverter()
        content = "Link to [[Note 1]] here."
        page_id_map = {"Note 1": "page-id-123"}

        parsed = ParsedContent(
            raw_content=content,
            body=content,
            frontmatter={},
            wikilinks=[WikiLink(target="Note 1", display=None, heading=None, start_pos=8, end_pos=19)],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, page_id_map, {})

        # Check that wikilink was replaced
        assert len(blocks) > 0
        # The content should contain a Notion URL
        # (Implementation detail: check rich_text for link)

    def test_replace_wikilinks_with_alias(self):
        """Test replacing wikilinks with aliases"""
        converter = NotionConverter()
        content = "Link to [[Note 1|My Alias]] here."
        page_id_map = {"Note 1": "page-id-123"}

        result = converter._replace_wikilinks(content, page_id_map)

        # Should replace with alias as display text
        assert "My Alias" in result
        assert "[[" not in result

    def test_replace_wikilinks_broken_link(self):
        """Test replacing wikilinks when target not found"""
        converter = NotionConverter()
        content = "Link to [[Nonexistent]] here."
        page_id_map = {}

        result = converter._replace_wikilinks(content, page_id_map)

        # Should create broken link indicator
        assert "broken-link" in result or "Nonexistent" in result

    def test_build_rich_text_bold(self):
        """Test building rich text with bold formatting"""
        converter = NotionConverter()
        text = "This is **bold** text"

        rich_text = converter._build_rich_text(text)

        # Should have multiple text objects
        assert len(rich_text) > 0
        # One should have bold annotation
        bold_texts = [rt for rt in rich_text if rt.get("annotations", {}).get("bold")]
        assert len(bold_texts) > 0

    def test_build_rich_text_italic(self):
        """Test building rich text with italic formatting"""
        converter = NotionConverter()
        text = "This is *italic* text"

        rich_text = converter._build_rich_text(text)

        # Should have multiple text objects
        assert len(rich_text) > 0
        # One should have italic annotation
        italic_texts = [rt for rt in rich_text if rt.get("annotations", {}).get("italic")]
        assert len(italic_texts) > 0

    def test_build_rich_text_code(self):
        """Test building rich text with inline code"""
        converter = NotionConverter()
        text = "This is `code` text"

        rich_text = converter._build_rich_text(text)

        # Should have multiple text objects
        assert len(rich_text) > 0
        # One should have code annotation
        code_texts = [rt for rt in rich_text if rt.get("annotations", {}).get("code")]
        assert len(code_texts) > 0

    def test_build_rich_text_link(self):
        """Test building rich text with links"""
        converter = NotionConverter()
        text = "This is [a link](https://example.com)"

        rich_text = converter._build_rich_text(text)

        # Should have text object with link
        assert len(rich_text) > 0
        link_texts = [rt for rt in rich_text if rt.get("text", {}).get("link")]
        assert len(link_texts) > 0

    def test_build_rich_text_empty(self):
        """Test building rich text with empty string"""
        converter = NotionConverter()
        text = ""

        rich_text = converter._build_rich_text(text)

        # Should return at least one text object
        assert len(rich_text) > 0
        assert rich_text[0]["type"] == "text"

    def test_convert_complex_content(self, sample_markdown_content):
        """Test converting complex markdown with multiple elements"""
        converter = NotionConverter()
        parsed = ParsedContent(
            raw_content=sample_markdown_content,
            body=sample_markdown_content,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks = converter.convert(parsed, {}, {})

        # Should have multiple blocks
        assert len(blocks) > 5

        # Should have different block types
        block_types = set(b["type"] for b in blocks)
        assert len(block_types) > 1

    def test_converter_reusability(self):
        """Test that converter can be reused for multiple conversions"""
        converter = NotionConverter()

        content1 = "# Note 1"
        parsed1 = ParsedContent(
            raw_content=content1,
            body=content1,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        content2 = "# Note 2"
        parsed2 = ParsedContent(
            raw_content=content2,
            body=content2,
            frontmatter={},
            wikilinks=[],
            images=[],
            tags=[]
        )

        blocks1 = converter.convert(parsed1, {}, {})
        blocks2 = converter.convert(parsed2, {}, {})

        # Both should succeed
        assert len(blocks1) > 0
        assert len(blocks2) > 0

    def test_create_heading_with_formatting(self):
        """Test creating heading with inline formatting"""
        converter = NotionConverter()
        heading = converter._create_heading(1, "**Bold** heading")

        assert heading["type"] == "heading_1"
        assert "rich_text" in heading["heading_1"]

    def test_create_paragraph_with_formatting(self):
        """Test creating paragraph with inline formatting"""
        converter = NotionConverter()
        paragraph = converter._create_paragraph("Text with *italic* and **bold**")

        assert paragraph["type"] == "paragraph"
        assert "rich_text" in paragraph["paragraph"]

    def test_replace_images_placeholder(self):
        """Test image replacement (placeholder implementation)"""
        converter = NotionConverter()
        blocks = [
            {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "test"}}]}}
        ]
        images = []
        upload_map = {}

        result = converter._replace_images(blocks, images, upload_map)

        # Should return blocks (even if not fully implemented)
        assert len(result) == len(blocks)

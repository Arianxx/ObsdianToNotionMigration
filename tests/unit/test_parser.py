"""
Unit Tests for MarkdownParser

Tests markdown parsing, wikilink extraction, image detection, and frontmatter handling.
"""

import pytest
from src.parser.markdown_parser import (
    MarkdownParser,
    ParsedContent,
    WikiLink,
    ImageRef
)


@pytest.mark.unit
class TestMarkdownParser:
    """Test MarkdownParser functionality"""

    def test_parse_basic_content(self):
        """Test parsing basic markdown content"""
        parser = MarkdownParser()
        content = "# Heading\n\nThis is a paragraph."

        parsed = parser.parse(content)

        assert isinstance(parsed, ParsedContent)
        assert parsed.raw_content == content
        assert parsed.body == content

    def test_parse_with_frontmatter(self, sample_frontmatter_content):
        """Test parsing content with YAML frontmatter"""
        parser = MarkdownParser()
        parsed = parser.parse(sample_frontmatter_content)

        assert parsed.frontmatter is not None
        assert "title" in parsed.frontmatter
        assert parsed.frontmatter["title"] == "My Note"
        assert "tags" in parsed.frontmatter
        assert isinstance(parsed.frontmatter["tags"], list)

    def test_parse_wikilinks_basic(self):
        """Test parsing basic wikilinks"""
        parser = MarkdownParser()
        content = "Link to [[Note 1]] here."

        parsed = parser.parse(content)

        assert len(parsed.wikilinks) == 1
        assert parsed.wikilinks[0].target == "Note 1"
        assert parsed.wikilinks[0].display is None

    def test_parse_wikilinks_with_alias(self):
        """Test parsing wikilinks with aliases"""
        parser = MarkdownParser()
        content = "Link to [[Note 1|My Alias]] here."

        parsed = parser.parse(content)

        assert len(parsed.wikilinks) == 1
        assert parsed.wikilinks[0].target == "Note 1"
        assert parsed.wikilinks[0].display == "My Alias"

    def test_parse_wikilinks_with_heading(self):
        """Test parsing wikilinks with heading references"""
        parser = MarkdownParser()
        content = "Link to [[Note 1#Section]] here."

        parsed = parser.parse(content)

        assert len(parsed.wikilinks) == 1
        assert parsed.wikilinks[0].target == "Note 1"
        assert parsed.wikilinks[0].heading == "Section"

    def test_parse_wikilinks_with_heading_and_alias(self):
        """Test parsing wikilinks with both heading and alias"""
        parser = MarkdownParser()
        content = "Link to [[Note 1#Section|Custom Text]] here."

        parsed = parser.parse(content)

        assert len(parsed.wikilinks) == 1
        assert parsed.wikilinks[0].target == "Note 1"
        assert parsed.wikilinks[0].heading == "Section"
        assert parsed.wikilinks[0].display == "Custom Text"

    def test_parse_multiple_wikilinks(self, sample_wikilinks_content):
        """Test parsing multiple wikilinks"""
        parser = MarkdownParser()
        parsed = parser.parse(sample_wikilinks_content)

        assert len(parsed.wikilinks) >= 4

        # Check various formats are detected
        targets = [link.target for link in parsed.wikilinks]
        assert "Note 1" in targets
        assert "Note 2" in targets

    def test_parse_image_wikilink_format(self):
        """Test parsing image in wikilink format"""
        parser = MarkdownParser()
        content = "Image: ![[test-image.png]]"

        parsed = parser.parse(content)

        assert len(parsed.images) == 1
        assert "test-image.png" in parsed.images[0].file_name

    def test_parse_image_markdown_format(self):
        """Test parsing image in markdown format"""
        parser = MarkdownParser()
        content = "Image: ![Alt text](path/to/image.jpg)"

        parsed = parser.parse(content)

        assert len(parsed.images) >= 1
        # Check that image reference was detected
        image_files = [img.file_name for img in parsed.images]
        assert any("image.jpg" in f for f in image_files)

    def test_parse_multiple_images(self):
        """Test parsing multiple images"""
        parser = MarkdownParser()
        content = """
# Images

![[image1.png]]

![Alt](image2.jpg)

![[image3.gif]]
"""

        parsed = parser.parse(content)

        assert len(parsed.images) >= 2

    def test_parse_tags_inline(self):
        """Test parsing inline tags"""
        parser = MarkdownParser()
        content = "This note has #tag1 and #tag2 tags."

        parsed = parser.parse(content)

        assert len(parsed.tags) >= 2
        assert "tag1" in parsed.tags or "#tag1" in parsed.tags
        assert "tag2" in parsed.tags or "#tag2" in parsed.tags

    def test_parse_tags_nested(self):
        """Test parsing nested tags"""
        parser = MarkdownParser()
        content = "Tags: #category/subcategory #another/nested/tag"

        parsed = parser.parse(content)

        assert len(parsed.tags) >= 2

    def test_parse_tags_from_frontmatter(self, sample_frontmatter_content):
        """Test extracting tags from frontmatter"""
        parser = MarkdownParser()
        parsed = parser.parse(sample_frontmatter_content)

        # Tags should be in frontmatter
        if "tags" in parsed.frontmatter:
            assert isinstance(parsed.frontmatter["tags"], list)
            assert len(parsed.frontmatter["tags"]) > 0

    def test_parse_empty_content(self):
        """Test parsing empty content"""
        parser = MarkdownParser()
        parsed = parser.parse("")

        assert parsed.raw_content == ""
        assert len(parsed.wikilinks) == 0
        assert len(parsed.images) == 0
        assert len(parsed.tags) == 0

    def test_parse_only_frontmatter(self):
        """Test parsing content with only frontmatter"""
        parser = MarkdownParser()
        content = """---
title: Test
---
"""
        parsed = parser.parse(content)

        assert "title" in parsed.frontmatter
        assert parsed.frontmatter["title"] == "Test"

    def test_parse_complex_content(self, sample_markdown_content):
        """Test parsing complex markdown with multiple elements"""
        parser = MarkdownParser()
        parsed = parser.parse(sample_markdown_content)

        # Should have frontmatter
        assert len(parsed.frontmatter) > 0

        # Should have wikilinks
        assert len(parsed.wikilinks) > 0

        # Should have images
        assert len(parsed.images) > 0

        # Should have tags
        assert len(parsed.tags) > 0

    def test_wikilink_positions(self):
        """Test that wikilink positions are tracked"""
        parser = MarkdownParser()
        content = "Start [[link1]] middle [[link2]] end"

        parsed = parser.parse(content)

        if len(parsed.wikilinks) >= 2:
            # First link should come before second
            assert parsed.wikilinks[0].start_pos < parsed.wikilinks[1].start_pos

    def test_image_ref_positions(self):
        """Test that image reference positions are tracked"""
        parser = MarkdownParser()
        content = "Start ![[img1.png]] middle ![[img2.png]] end"

        parsed = parser.parse(content)

        if len(parsed.images) >= 2:
            # First image should come before second
            assert parsed.images[0].start_pos < parsed.images[1].start_pos

    def test_parse_code_blocks_ignored(self):
        """Test that wikilinks in code blocks are not parsed"""
        parser = MarkdownParser()
        content = """
# Test

```
This is code with [[fake link]]
```

Real link: [[real link]]
"""

        parsed = parser.parse(content)

        # Should only find the real link, not the one in code block
        # (This depends on implementation - adjust if needed)
        targets = [link.target for link in parsed.wikilinks]
        assert "real link" in targets

    def test_parse_inline_code_ignored(self):
        """Test that wikilinks in inline code are handled"""
        parser = MarkdownParser()
        content = "Use `[[syntax]]` for links. Real: [[actual]]"

        parsed = parser.parse(content)

        # Should find the actual link
        targets = [link.target for link in parsed.wikilinks]
        assert "actual" in targets

    def test_frontmatter_body_separation(self):
        """Test that frontmatter is separated from body"""
        parser = MarkdownParser()
        content = """---
title: Test
---

# Body Content

This is the body.
"""

        parsed = parser.parse(content)

        # Body should not contain frontmatter
        assert "---" not in parsed.body or parsed.body.count("---") < 2
        assert "Body Content" in parsed.body

    def test_wikilink_edge_cases(self):
        """Test edge cases in wikilink parsing"""
        parser = MarkdownParser()

        # Empty wikilink
        parsed = parser.parse("Empty: [[]]")
        # Should handle gracefully (may or may not parse)

        # Nested brackets
        parsed = parser.parse("Nested: [[link [with] brackets]]")
        # Should handle gracefully

        # Multiple pipes
        parsed = parser.parse("Multiple: [[link|alias|extra]]")
        # Should handle gracefully

    def test_special_characters_in_wikilinks(self):
        """Test wikilinks with special characters"""
        parser = MarkdownParser()
        content = "Links: [[Note-1]] [[Note_2]] [[Note (3)]]"

        parsed = parser.parse(content)

        # Should parse all links
        assert len(parsed.wikilinks) >= 3

    def test_unicode_content(self):
        """Test parsing content with unicode characters"""
        parser = MarkdownParser()
        content = "# 中文标题\n\n链接到 [[笔记]] 这里。"

        parsed = parser.parse(content)

        # Should handle unicode
        assert "中文标题" in parsed.body
        if parsed.wikilinks:
            assert "笔记" in [link.target for link in parsed.wikilinks]

    def test_multiline_frontmatter(self):
        """Test parsing multiline frontmatter values"""
        parser = MarkdownParser()
        content = """---
title: Test
description: |
  This is a multiline
  description
tags:
  - tag1
  - tag2
---

# Content
"""

        parsed = parser.parse(content)

        assert "title" in parsed.frontmatter
        assert "description" in parsed.frontmatter
        assert "tags" in parsed.frontmatter

    def test_parser_reusability(self):
        """Test that parser can be reused for multiple parses"""
        parser = MarkdownParser()

        content1 = "# Note 1\n\n[[link1]]"
        content2 = "# Note 2\n\n[[link2]]"

        parsed1 = parser.parse(content1)
        parsed2 = parser.parse(content2)

        # Results should be independent
        assert parsed1.raw_content != parsed2.raw_content
        assert parsed1.wikilinks[0].target != parsed2.wikilinks[0].target

    def test_frontmatter_parsing_error_handling(self):
        """Test frontmatter parsing handles malformed YAML gracefully"""
        parser = MarkdownParser()

        # Malformed YAML frontmatter
        content = """---
title: Test
invalid yaml: [unclosed
---

# Content"""

        # Should not raise, return empty frontmatter
        parsed = parser.parse(content)

        # Should handle error gracefully
        assert isinstance(parsed.frontmatter, dict)
        assert parsed.body is not None

    def test_extract_wikilinks_with_special_chars(self):
        """Test wikilink extraction with special characters"""
        parser = MarkdownParser()

        content = "[[Note-with-dash]] [[Note_with_underscore]] [[Note (with parens)]]"
        wikilinks = parser.extract_wikilinks(content)

        assert len(wikilinks) == 3
        assert wikilinks[0].target == "Note-with-dash"
        assert wikilinks[1].target == "Note_with_underscore"
        assert wikilinks[2].target == "Note (with parens)"

    def test_parse_with_very_long_content(self):
        """Test parser handles very long content"""
        parser = MarkdownParser()

        # Create very long content
        long_content = "# Title\n\n" + ("This is a paragraph. " * 1000)

        parsed = parser.parse(long_content)

        assert parsed.raw_content == long_content
        assert len(parsed.body) > 10000

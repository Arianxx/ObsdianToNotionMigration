"""
Markdown Parser Module

This module provides functionality to parse Markdown files and extract structured information
including frontmatter, wikilinks, images, and tags.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import re
import frontmatter
from markdown_it import MarkdownIt


@dataclass
class WikiLink:
    """
    Represents a wikilink (bidirectional link) in Obsidian format.

    Supports formats:
    - [[note]]
    - [[note|alias]]
    - [[note#heading]]
    - [[note#heading|alias]]
    """
    target: str                    # Target note name
    display: Optional[str] = None  # Display text (alias)
    heading: Optional[str] = None  # Heading link
    start_pos: int = 0             # Start position in content
    end_pos: int = 0               # End position in content


@dataclass
class ImageRef:
    """
    Represents an image reference in the markdown content.

    Supports formats:
    - ![[image.png]]
    - ![alt](path/to/image.jpg)
    """
    ref_text: str                  # Original reference text
    file_name: str                 # File name or path
    resolved_path: Optional[str] = None  # Resolved absolute path
    start_pos: int = 0             # Start position in content
    end_pos: int = 0               # End position in content


@dataclass
class ParsedContent:
    """
    Container for parsed markdown content.

    Attributes:
        raw_content: Original markdown content
        frontmatter: YAML frontmatter metadata
        wikilinks: List of extracted wikilinks
        images: List of extracted image references
        tags: List of extracted tags
        body: Content without frontmatter
    """
    raw_content: str
    frontmatter: Dict[str, Any] = field(default_factory=dict)
    wikilinks: List[WikiLink] = field(default_factory=list)
    images: List[ImageRef] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    body: str = ""  # Content without frontmatter


class MarkdownParser:
    """
    Parser for Obsidian-flavored Markdown files.

    This parser extracts:
    - YAML frontmatter
    - Wikilinks ([[note]], [[note|alias]], [[note#heading]])
    - Image references (![[image.png]], ![](path))
    - Tags (#tag, #nested/tag)

    Example:
        parser = MarkdownParser()
        content = "# Title\\n\\nLink to [[Note 1]]"
        parsed = parser.parse(content)
        print(parsed.wikilinks[0].target)  # "Note 1"
    """

    def __init__(self):
        """Initialize the markdown parser with markdown-it."""
        self.md = MarkdownIt('commonmark')

    def parse(self, content: str) -> ParsedContent:
        """
        Parse markdown content and extract all structured information.

        Args:
            content: Raw markdown content string

        Returns:
            ParsedContent object containing all extracted information

        Example:
            >>> parser = MarkdownParser()
            >>> content = "---\\ntitle: Test\\n---\\n\\n[[Link]]"
            >>> parsed = parser.parse(content)
            >>> parsed.frontmatter['title']
            'Test'
        """
        # Extract frontmatter first
        fm_data, body = self.extract_frontmatter(content)

        # Extract various elements from the body
        wikilinks = self.extract_wikilinks(body)
        images = self.extract_images(body)
        tags = self.extract_tags(body)

        return ParsedContent(
            raw_content=content,
            frontmatter=fm_data,
            wikilinks=wikilinks,
            images=images,
            tags=tags,
            body=body
        )

    def extract_frontmatter(self, content: str) -> Tuple[Dict[str, Any], str]:
        """
        Extract YAML frontmatter from markdown content.

        Frontmatter is expected to be at the beginning of the file,
        enclosed in --- delimiters.

        Args:
            content: Raw markdown content

        Returns:
            Tuple of (frontmatter_dict, content_without_frontmatter)

        Example:
            >>> parser = MarkdownParser()
            >>> content = "---\\ntitle: Test\\n---\\nBody"
            >>> fm, body = parser.extract_frontmatter(content)
            >>> fm['title']
            'Test'
            >>> body
            'Body'
        """
        try:
            post = frontmatter.loads(content)
            return post.metadata, post.content
        except Exception:
            # If frontmatter parsing fails, return empty dict and original content
            return {}, content

    def extract_wikilinks(self, content: str) -> List[WikiLink]:
        """
        Extract wikilinks from markdown content.

        Supports the following formats:
        - [[note]] - Simple link
        - [[note|alias]] - Link with display text
        - [[note#heading]] - Link to heading
        - [[note#heading|alias]] - Link to heading with display text

        Args:
            content: Markdown content to parse

        Returns:
            List of WikiLink objects

        Example:
            >>> parser = MarkdownParser()
            >>> content = "Link to [[Note 1]] and [[Note 2|Alias]]"
            >>> links = parser.extract_wikilinks(content)
            >>> len(links)
            2
            >>> links[0].target
            'Note 1'
            >>> links[1].display
            'Alias'
        """
        # Pattern explanation:
        # \[\[ - Opening brackets
        # ([^\]|#]+) - Capture group 1: target (anything except ], |, #)
        # (?:#([^\]|]+))? - Optional capture group 2: heading after #
        # (?:\|([^\]]+))? - Optional capture group 3: display text after |
        # \]\] - Closing brackets
        pattern = r'\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]'
        links = []

        for match in re.finditer(pattern, content):
            target = match.group(1).strip()
            heading = match.group(2).strip() if match.group(2) else None
            display = match.group(3).strip() if match.group(3) else None

            links.append(WikiLink(
                target=target,
                display=display,
                heading=heading,
                start_pos=match.start(),
                end_pos=match.end()
            ))

        return links

    def extract_images(self, content: str) -> List[ImageRef]:
        """
        Extract image references from markdown content.

        Supports two formats:
        - Wikilink format: ![[image.png]]
        - Markdown format: ![alt](path/to/image.jpg)

        Args:
            content: Markdown content to parse

        Returns:
            List of ImageRef objects

        Example:
            >>> parser = MarkdownParser()
            >>> content = "Image: ![[image.png]] and ![alt](path/img.jpg)"
            >>> images = parser.extract_images(content)
            >>> len(images)
            2
            >>> images[0].file_name
            'image.png'
            >>> images[1].file_name
            'path/img.jpg'
        """
        images = []

        # Wikilink format: ![[image.png]]
        wikilink_pattern = r'!\[\[([^\]]+)\]\]'
        for match in re.finditer(wikilink_pattern, content):
            file_name = match.group(1)
            images.append(ImageRef(
                ref_text=match.group(0),
                file_name=file_name,
                start_pos=match.start(),
                end_pos=match.end()
            ))

        # Markdown format: ![alt](path)
        markdown_pattern = r'!\[([^\]]*)\]\(([^)]+)\)'
        for match in re.finditer(markdown_pattern, content):
            file_name = match.group(2)
            images.append(ImageRef(
                ref_text=match.group(0),
                file_name=file_name,
                start_pos=match.start(),
                end_pos=match.end()
            ))

        return images

    def extract_tags(self, content: str) -> List[str]:
        """
        Extract tags from markdown content.

        Matches inline tags like #tag, #nested/tag, but not headings like # Heading.
        Tags must start with a letter and can contain letters, numbers, underscores,
        and forward slashes for nested tags.

        Args:
            content: Markdown content to parse

        Returns:
            List of unique tag strings (without the # prefix)

        Example:
            >>> parser = MarkdownParser()
            >>> content = "Tags: #tag1 #tag2 #nested/tag"
            >>> tags = parser.extract_tags(content)
            >>> len(tags)
            3
            >>> 'tag1' in tags
            True
            >>> 'nested/tag' in tags
            True
        """
        # Pattern explanation:
        # (?<!#) - Negative lookbehind: not preceded by #
        # # - The hash symbol
        # ([a-zA-Z][a-zA-Z0-9_/-]*) - Capture: starts with letter, followed by letters/numbers/_/-/
        pattern = r'(?<!#)#([a-zA-Z][a-zA-Z0-9_/-]*)'
        tags = re.findall(pattern, content)
        return list(set(tags))  # Remove duplicates

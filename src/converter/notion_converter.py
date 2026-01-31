"""
Notion Converter Module

This module converts parsed Markdown content into Notion block structures.
It handles the transformation of various Markdown elements (headings, paragraphs,
lists, code blocks, etc.) into Notion's block format.
"""

from typing import List, Dict, Any, Tuple
from markdown_it import MarkdownIt
import re
from ..parser.markdown_parser import ParsedContent, ImageRef


class NotionConverter:
    """
    Converter for transforming Markdown content into Notion blocks.

    This converter:
    - Replaces wikilinks with Notion page links
    - Converts Markdown syntax to Notion block structures
    - Handles rich text formatting (bold, italic, code, links)
    - Processes images and embeds

    Example:
        converter = NotionConverter()
        blocks = converter.convert(parsed_content, page_id_map, upload_map)
    """

    def __init__(self):
        """Initialize the Notion converter with markdown-it parser."""
        self.md = MarkdownIt('commonmark')

    def convert(
        self,
        parsed: ParsedContent,
        page_id_map: Dict[str, str],
        upload_map: Dict[str, str]
    ) -> List[Dict]:
        """
        Convert parsed Markdown content to Notion blocks.

        Args:
            parsed: ParsedContent object from MarkdownParser
            page_id_map: Mapping of note names to Notion page IDs
            upload_map: Mapping of local image paths to Notion upload IDs

        Returns:
            List of Notion block dictionaries ready for API submission

        Example:
            >>> converter = NotionConverter()
            >>> blocks = converter.convert(parsed, {"Note": "page-id"}, {})
            >>> blocks[0]['type']
            'paragraph'
        """
        # Replace wikilinks with Notion links
        content = self._replace_wikilinks(parsed.body, page_id_map)

        # Parse Markdown into tokens
        tokens = self.md.parse(content)

        # Convert tokens to Notion blocks
        blocks = []
        i = 0
        while i < len(tokens):
            token = tokens[i]

            if token.type == 'heading_open':
                level = int(token.tag[1])
                content_token = tokens[i + 1]
                blocks.append(self._create_heading(level, content_token.content))
                i += 3  # heading_open, inline, heading_close

            elif token.type == 'paragraph_open':
                content_token = tokens[i + 1]
                blocks.append(self._create_paragraph(content_token.content))
                i += 3  # paragraph_open, inline, paragraph_close

            elif token.type == 'bullet_list_open':
                list_blocks, consumed = self._create_list(tokens[i:], 'bulleted')
                blocks.extend(list_blocks)
                i += consumed

            elif token.type == 'ordered_list_open':
                list_blocks, consumed = self._create_list(tokens[i:], 'numbered')
                blocks.extend(list_blocks)
                i += consumed

            elif token.type == 'fence':
                blocks.append(self._create_code_block(token))
                i += 1

            elif token.type == 'blockquote_open':
                quote_blocks, consumed = self._create_quote(tokens[i:])
                blocks.extend(quote_blocks)
                i += consumed

            elif token.type == 'hr':
                blocks.append({"type": "divider", "divider": {}})
                i += 1

            else:
                i += 1

        # Replace images with Notion image blocks
        blocks = self._replace_images(blocks, parsed.images, upload_map)

        return blocks

    def _create_heading(self, level: int, content: str) -> Dict:
        """
        Create a Notion heading block.

        Notion supports heading levels 1-3. Higher levels are capped at 3.

        Args:
            level: Heading level (1-6 from Markdown)
            content: Heading text content

        Returns:
            Notion heading block dictionary
        """
        if level > 3:
            level = 3  # Notion only supports h1-h3

        return {
            "type": f"heading_{level}",
            f"heading_{level}": {
                "rich_text": self._build_rich_text(content)
            }
        }

    def _create_paragraph(self, content: str) -> Dict:
        """
        Create a Notion paragraph block.

        Args:
            content: Paragraph text content

        Returns:
            Notion paragraph block dictionary
        """
        return {
            "type": "paragraph",
            "paragraph": {
                "rich_text": self._build_rich_text(content)
            }
        }

    def _create_list(self, tokens: List, list_type: str) -> Tuple[List[Dict], int]:
        """
        Create Notion list item blocks.

        Handles both bulleted and numbered lists, as well as task lists
        (checkboxes) in the format [ ] or [x].

        Args:
            tokens: List of markdown-it tokens starting with list_open
            list_type: Either 'bulleted' or 'numbered'

        Returns:
            Tuple of (list of block dictionaries, number of tokens consumed)
        """
        blocks = []
        i = 1  # Skip list_open

        while i < len(tokens) and tokens[i].type != f'{list_type}_list_close':
            if tokens[i].type == 'list_item_open':
                # Get content from inline token
                content_token = tokens[i + 2]  # list_item_open, paragraph_open, inline
                content = content_token.content if content_token.type == 'inline' else ""

                # Check if this is a task list item
                task_match = re.match(r'^\[([ xX])\] (.+)$', content)
                if task_match:
                    checked = task_match.group(1).lower() == 'x'
                    content = task_match.group(2)
                    blocks.append({
                        "type": "to_do",
                        "to_do": {
                            "rich_text": self._build_rich_text(content),
                            "checked": checked
                        }
                    })
                else:
                    block_type = "bulleted_list_item" if list_type == "bulleted" else "numbered_list_item"
                    blocks.append({
                        "type": block_type,
                        block_type: {
                            "rich_text": self._build_rich_text(content)
                        }
                    })

            i += 1

        return blocks, i + 1

    def _create_code_block(self, token) -> Dict:
        """
        Create a Notion code block.

        Maps common language abbreviations to Notion's expected language names.

        Args:
            token: markdown-it fence token containing code content

        Returns:
            Notion code block dictionary
        """
        language = token.info or "plain text"

        # Map common language abbreviations to Notion's expected names
        language_map = {
            "js": "javascript",
            "ts": "typescript",
            "py": "python",
            "rb": "ruby",
            "sh": "shell",
            "bash": "bash"
        }
        language = language_map.get(language, language)

        return {
            "type": "code",
            "code": {
                "rich_text": [{"type": "text", "text": {"content": token.content}}],
                "language": language
            }
        }

    def _create_quote(self, tokens: List) -> Tuple[List[Dict], int]:
        """
        Create a Notion quote block.

        Args:
            tokens: List of markdown-it tokens starting with blockquote_open

        Returns:
            Tuple of (list containing quote block, number of tokens consumed)
        """
        blocks = []
        i = 1  # Skip blockquote_open

        content_parts = []
        while i < len(tokens) and tokens[i].type != 'blockquote_close':
            if tokens[i].type == 'inline':
                content_parts.append(tokens[i].content)
            i += 1

        content = "\n".join(content_parts)
        blocks.append({
            "type": "quote",
            "quote": {
                "rich_text": self._build_rich_text(content)
            }
        })

        return blocks, i + 1

    def _build_rich_text(self, text: str) -> List[Dict]:
        """
        Build Notion rich_text array with formatting.

        Processes inline Markdown formatting:
        - **bold**
        - *italic*
        - `code`
        - [text](url) links

        Args:
            text: Text content with Markdown formatting

        Returns:
            List of Notion rich_text objects

        Note:
            This is a simplified implementation. A production version would
            use a more sophisticated parser to handle nested formatting.
        """
        rich_text = []

        # Split text by formatting markers
        # Pattern matches: **bold**, *italic*, `code`, [text](url)
        parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`|\[.*?\]\(.*?\))', text)

        for part in parts:
            if not part:
                continue

            annotations = {
                "bold": False,
                "italic": False,
                "code": False
            }
            content = part
            link = None

            # Bold: **text**
            if part.startswith('**') and part.endswith('**'):
                annotations["bold"] = True
                content = part[2:-2]
            # Italic: *text*
            elif part.startswith('*') and part.endswith('*'):
                annotations["italic"] = True
                content = part[1:-1]
            # Code: `text`
            elif part.startswith('`') and part.endswith('`'):
                annotations["code"] = True
                content = part[1:-1]
            # Link: [text](url)
            elif '[' in part and '](' in part:
                match = re.match(r'\[([^\]]+)\]\(([^)]+)\)', part)
                if match:
                    content = match.group(1)
                    link = {"url": match.group(2)}

            text_obj = {
                "type": "text",
                "text": {"content": content},
                "annotations": annotations
            }

            if link:
                text_obj["text"]["link"] = link

            rich_text.append(text_obj)

        # Return at least one text object even if empty
        return rich_text if rich_text else [{"type": "text", "text": {"content": text}}]

    def _replace_wikilinks(self, content: str, page_id_map: Dict[str, str]) -> str:
        """
        Replace Obsidian wikilinks with Notion page links.

        Converts [[Note]] to [Note](https://notion.so/page-id) format.
        If the target page is not found in the map, creates a broken link.

        Args:
            content: Markdown content with wikilinks
            page_id_map: Mapping of note names to Notion page IDs

        Returns:
            Content with wikilinks replaced by Markdown links
        """
        def replace(match):
            target = match.group(1)
            display = match.group(3) if match.group(3) else target

            if target in page_id_map:
                page_id = page_id_map[target]
                # Notion URLs use page IDs without hyphens
                url = f"https://notion.so/{page_id.replace('-', '')}"
                return f"[{display}]({url})"
            else:
                # Create a broken link indicator
                return f"[{display}](broken-link)"

        # Pattern matches: [[target]], [[target#heading]], [[target|display]], [[target#heading|display]]
        pattern = r'\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]'
        return re.sub(pattern, replace, content)

    def _replace_images(
        self,
        blocks: List[Dict],
        images: List[ImageRef],
        upload_map: Dict[str, str]
    ) -> List[Dict]:
        """
        Replace image references with Notion image blocks.

        Detects paragraphs containing ![[image]] references and converts them
        to proper Notion image blocks using uploaded file IDs.

        Args:
            blocks: List of Notion blocks
            images: List of ImageRef objects from parser
            upload_map: Mapping of local paths to Notion upload IDs

        Returns:
            List of blocks with images replaced by image blocks
        """
        new_blocks = []

        # Create a map of image filenames to upload IDs for quick lookup
        image_upload_map = {}
        for img_ref in images:
            if img_ref.resolved_path and img_ref.resolved_path in upload_map:
                image_upload_map[img_ref.file_name] = upload_map[img_ref.resolved_path]

        for block in blocks:
            if block["type"] == "paragraph":
                # Get paragraph text content
                rich_text = block["paragraph"]["rich_text"]
                if not rich_text:
                    new_blocks.append(block)
                    continue

                # Combine all text content
                full_text = "".join([rt.get("text", {}).get("content", "") for rt in rich_text])

                # Find all image references: ![[image.png]]
                image_pattern = r'!\[\[([^\]]+)\]\]'
                matches = list(re.finditer(image_pattern, full_text))

                if not matches:
                    # No images in this paragraph
                    new_blocks.append(block)
                    continue

                # Split paragraph by images
                last_end = 0
                for match in matches:
                    # Add text before image (if any)
                    text_before = full_text[last_end:match.start()].strip()
                    if text_before:
                        new_blocks.append({
                            "type": "paragraph",
                            "paragraph": {
                                "rich_text": self._build_rich_text(text_before)
                            }
                        })

                    # Add image block
                    image_filename = match.group(1)
                    if image_filename in image_upload_map:
                        file_id = image_upload_map[image_filename]
                        # Use file_id from Notion file upload API
                        new_blocks.append({
                            "type": "image",
                            "image": {
                                "type": "file",
                                "file": {
                                    "file_id": file_id
                                }
                            }
                        })
                    else:
                        # Image not uploaded, add as text
                        new_blocks.append({
                            "type": "paragraph",
                            "paragraph": {
                                "rich_text": [{
                                    "type": "text",
                                    "text": {"content": f"[Image not found: {image_filename}]"}
                                }]
                            }
                        })

                    last_end = match.end()

                # Add remaining text after last image (if any)
                text_after = full_text[last_end:].strip()
                if text_after:
                    new_blocks.append({
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": self._build_rich_text(text_after)
                        }
                    })

            else:
                new_blocks.append(block)

        return new_blocks

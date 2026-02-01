"""
Notion Converter Module

This module converts parsed Markdown content into Notion block structures.
It handles the transformation of various Markdown elements (headings, paragraphs,
lists, code blocks, etc.) into Notion's block format.
"""

from typing import List, Dict, Any, Tuple
from markdown_it import MarkdownIt
import re
import logging
from ..parser.markdown_parser import ParsedContent, ImageRef

logger = logging.getLogger(__name__)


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

    def _sanitize_content(self, content: str) -> str:
        """
        Sanitize content to handle Notion API limitations and unsupported formats.

        Fixes:
        1. Remove unsupported URL protocols (evernote://, obsidian://)
        2. Split paragraphs exceeding 2000 characters
        3. Trim whitespace from code block language identifiers

        Args:
            content: Raw markdown content

        Returns:
            Sanitized content
        """
        # 1. Remove unsupported URL protocols
        # Replace evernote:// and obsidian:// links with plain text
        content = re.sub(r'\[([^\]]+)\]\((evernote|obsidian)://[^\)]+\)', r'\1', content)
        logger.debug("Removed unsupported URL protocols (evernote://, obsidian://)")

        # 2. Split long paragraphs (>2000 chars)
        # Split by double newlines to identify paragraphs
        paragraphs = content.split('\n\n')
        new_paragraphs = []

        for para in paragraphs:
            if len(para) > 2000:
                # Split long paragraph into chunks of ~1900 chars at sentence boundaries
                logger.warning(f"Found paragraph with {len(para)} characters, splitting...")
                chunks = self._split_long_paragraph(para, max_length=1900)
                new_paragraphs.extend(chunks)
            else:
                new_paragraphs.append(para)

        content = '\n\n'.join(new_paragraphs)

        # 3. Trim whitespace from code block language identifiers
        # Pattern: ```  rust or ```   (spaces before/after language)
        def trim_code_language(match):
            language = match.group(1).strip()
            # If language is empty or only whitespace, use "plain text"
            if not language:
                language = "plain text"
            return f"```{language}\n"

        content = re.sub(r'```([^\n]*)\n', trim_code_language, content)
        logger.debug("Trimmed whitespace from code block language identifiers")

        return content

    def _split_long_paragraph(self, paragraph: str, max_length: int = 1900) -> List[str]:
        """
        Split a long paragraph into smaller chunks at sentence boundaries.

        Args:
            paragraph: Long paragraph text
            max_length: Maximum length per chunk

        Returns:
            List of paragraph chunks
        """
        # Try to split at sentence boundaries (. ! ?)
        sentences = re.split(r'([.!?]+\s+)', paragraph)

        chunks = []
        current_chunk = ""

        for i in range(0, len(sentences), 2):
            sentence = sentences[i]
            separator = sentences[i + 1] if i + 1 < len(sentences) else ""
            combined = sentence + separator

            # If a single sentence is too long, split it by words
            if len(combined) > max_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = ""

                # Split long sentence by words
                word_chunks = self._split_by_words(combined, max_length)
                chunks.extend(word_chunks[:-1])  # Add all but last chunk
                current_chunk = word_chunks[-1] if word_chunks else ""
                continue

            if len(current_chunk) + len(combined) > max_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = combined
            else:
                current_chunk += combined

        if current_chunk:
            chunks.append(current_chunk.strip())

        logger.debug(f"Split paragraph into {len(chunks)} chunks")
        return chunks

    def _split_by_words(self, text: str, max_length: int) -> List[str]:
        """
        Split text by words when sentence-based splitting isn't enough.

        Args:
            text: Text to split
            max_length: Maximum length per chunk

        Returns:
            List of text chunks
        """
        words = text.split()
        chunks = []
        current_chunk = ""

        for word in words:
            # If single word is too long, split it by characters
            if len(word) > max_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = ""

                # Split long word into character chunks
                for i in range(0, len(word), max_length):
                    chunks.append(word[i:i + max_length])
                continue

            if len(current_chunk) + len(word) + 1 > max_length:
                chunks.append(current_chunk.strip())
                current_chunk = word
            else:
                current_chunk += (" " if current_chunk else "") + word

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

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
        # IMPORTANT: Replace images BEFORE replacing wikilinks
        # This prevents ![[image.png]] from being converted to broken links
        logger.debug(f"Converting content with {len(parsed.images)} images, upload_map has {len(upload_map)} entries")
        logger.debug(f"Original content preview: {parsed.body[:200]}")

        # Sanitize content before processing
        content = self._sanitize_content(parsed.body)

        content = self._replace_image_syntax(content, parsed.images, upload_map)
        logger.debug(f"After image replacement (length={len(content)}): {content[:1000]}")

        # Replace wikilinks with Notion links
        content = self._replace_wikilinks(content, page_id_map)

        # Parse Markdown into tokens
        tokens = self.md.parse(content)
        logger.debug(f"Parsed {len(tokens)} tokens")
        for idx, token in enumerate(tokens):  # Log ALL tokens
            logger.debug(f"Token {idx}: type={token.type}, tag={token.tag}, content={token.content[:100] if token.content else 'N/A'}")

        # Convert tokens to Notion blocks
        blocks = []
        i = 0
        while i < len(tokens):
            token = tokens[i]
            logger.debug(f"Processing token {i}/{len(tokens)}: type={token.type}")

            if token.type == 'heading_open':
                level = int(token.tag[1])
                content_token = tokens[i + 1]
                blocks.append(self._create_heading(level, content_token.content))
                i += 3  # heading_open, inline, heading_close

            elif token.type == 'paragraph_open':
                content_token = tokens[i + 1]
                content = content_token.content

                # Check if this is an image marker
                image_marker_pattern = r'^\[NOTION-IMAGE:([^\]]+)\]$'
                match = re.match(image_marker_pattern, content.strip())

                logger.debug(f"Processing paragraph: content='{content[:100]}', is_image_marker={match is not None}")

                if match:
                    # This is an image marker, create image block
                    file_upload_id = match.group(1)
                    logger.debug(f"Found image marker in paragraph, creating image block: {file_upload_id}")
                    blocks.append({
                        "type": "image",
                        "image": {
                            "file_upload": {
                                "id": file_upload_id
                            }
                        }
                    })
                else:
                    # Regular paragraph (may be split into multiple blocks)
                    para_blocks = self._create_paragraph(content)
                    blocks.extend(para_blocks)

                i += 3  # paragraph_open, inline, paragraph_close

            elif token.type == 'bullet_list_open':
                logger.debug(f"Processing bullet list starting at token {i}")
                list_blocks, consumed = self._create_list(tokens[i:], 'bulleted')
                logger.debug(f"Bullet list consumed {consumed} tokens, created {len(list_blocks)} blocks")
                blocks.extend(list_blocks)
                i += consumed

            elif token.type == 'ordered_list_open':
                list_blocks, consumed = self._create_list(tokens[i:], 'numbered')
                blocks.extend(list_blocks)
                i += consumed

            elif token.type == 'fence':
                code_blocks = self._create_code_block(token)
                blocks.extend(code_blocks)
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

        # Convert image markers to Notion image blocks
        logger.debug(f"Before image marker conversion: {len(blocks)} blocks")
        for idx, block in enumerate(blocks):
            logger.debug(f"Block {idx}: type={block['type']}, text={self._extract_block_text(block)[:100]}")
        blocks = self._convert_image_markers(blocks)
        logger.debug(f"After image marker conversion: {len(blocks)} blocks")

        return blocks

    def _convert_image_markers(self, blocks: List[Dict]) -> List[Dict]:
        """
        Convert [NOTION-IMAGE:file_id] markers to Notion image blocks.

        Args:
            blocks: List of Notion blocks that may contain image markers

        Returns:
            List of blocks with image markers converted to image blocks
        """
        logger.debug(f"Converting image markers in {len(blocks)} blocks")
        new_blocks = []
        image_marker_pattern = r'\[NOTION-IMAGE:([^\]]+)\]'

        for block_idx, block in enumerate(blocks):
            # Check if block contains image markers in its text content
            block_text = self._extract_block_text(block)

            if not block_text or '[NOTION-IMAGE:' not in block_text:
                new_blocks.append(block)
                continue

            logger.debug(f"Block {block_idx} contains image marker: {block_text[:200]}")

            # Split by image markers
            parts = re.split(image_marker_pattern, block_text)
            logger.debug(f"Split into {len(parts)} parts: {[p[:50] for p in parts]}")

            for i, part in enumerate(parts):
                part = part.strip()
                if not part:
                    continue

                # Odd indices are file_ids (captured groups)
                if i % 2 == 1:
                    # This is a file_id, create image block
                    logger.debug(f"Creating image block with file_id: {part}")
                    new_blocks.append({
                        "type": "image",
                        "image": {
                            "file_upload": {
                                "id": part
                            }
                        }
                    })
                else:
                    # This is text, create appropriate block
                    if part:
                        block_type = block["type"]
                        if block_type == "paragraph":
                            new_blocks.append({
                                "type": "paragraph",
                                "paragraph": {
                                    "rich_text": self._build_rich_text(part)
                                }
                            })
                        elif block_type.endswith("_list_item"):
                            new_blocks.append({
                                "type": block_type,
                                block_type: {
                                    "rich_text": self._build_rich_text(part)
                                }
                            })
                        else:
                            # For other block types, keep original
                            new_blocks.append(block)

        logger.debug(f"After conversion: {len(new_blocks)} blocks")
        return new_blocks

    def _extract_block_text(self, block: Dict) -> str:
        """
        Extract text content from a block.

        Args:
            block: Notion block dictionary

        Returns:
            Combined text content from the block
        """
        block_type = block["type"]

        if block_type == "paragraph":
            rich_text = block.get("paragraph", {}).get("rich_text", [])
        elif block_type.endswith("_list_item"):
            rich_text = block.get(block_type, {}).get("rich_text", [])
        elif block_type.startswith("heading_"):
            rich_text = block.get(block_type, {}).get("rich_text", [])
        else:
            return ""

        return "".join([rt.get("text", {}).get("content", "") for rt in rich_text])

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

    def _create_paragraph(self, content: str) -> List[Dict]:
        """
        Create Notion paragraph block(s).

        If content exceeds 2000 characters, splits into multiple paragraphs.

        Args:
            content: Paragraph text content

        Returns:
            List of Notion paragraph block dictionaries
        """
        # If content is under 2000 chars, return single block
        if len(content) <= 2000:
            return [{
                "type": "paragraph",
                "paragraph": {
                    "rich_text": self._build_rich_text(content)
                }
            }]

        # Split long content into multiple paragraphs
        logger.warning(f"Paragraph has {len(content)} characters, splitting into multiple blocks")
        chunks = self._split_long_paragraph(content, max_length=1900)

        blocks = []
        for chunk in chunks:
            blocks.append({
                "type": "paragraph",
                "paragraph": {
                    "rich_text": self._build_rich_text(chunk)
                }
            })

        logger.debug(f"Split paragraph into {len(blocks)} blocks")
        return blocks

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

        # markdown-it uses "bullet" not "bulleted", "ordered" not "numbered"
        md_list_type = 'bullet' if list_type == 'bulleted' else 'ordered'
        close_type = f'{md_list_type}_list_close'
        logger.debug(f"_create_list: looking for {close_type}, total tokens={len(tokens)}")

        while i < len(tokens):
            token_type = tokens[i].type
            logger.debug(f"_create_list: i={i}, token_type={token_type}")

            if token_type == close_type:
                logger.debug(f"_create_list: found {close_type} at i={i}")
                break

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

        logger.debug(f"_create_list: returning {len(blocks)} blocks, consumed {i + 1} tokens")
        return blocks, i + 1

    def _create_code_block(self, token) -> List[Dict]:
        """
        Create Notion code block(s).

        Maps common language abbreviations to Notion's expected language names.
        Also trims whitespace from language identifiers.
        Splits code blocks exceeding 2000 characters into multiple blocks.

        Args:
            token: markdown-it fence token containing code content

        Returns:
            List of Notion code block dictionaries (may be multiple if content is long)
        """
        # Trim whitespace and handle empty language
        language = (token.info or "").strip()
        if not language:
            language = "plain text"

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

        content = token.content

        # If content is under 2000 chars, return single block
        if len(content) <= 2000:
            return [{
                "type": "code",
                "code": {
                    "rich_text": [{"type": "text", "text": {"content": content}}],
                    "language": language
                }
            }]

        # Split long code into multiple blocks
        logger.warning(f"Code block has {len(content)} characters, splitting into multiple blocks")
        blocks = []
        chunks = self._split_code_content(content, max_length=1900)

        for i, chunk in enumerate(chunks):
            blocks.append({
                "type": "code",
                "code": {
                    "rich_text": [{"type": "text", "text": {"content": chunk}}],
                    "language": language
                }
            })

        logger.debug(f"Split code block into {len(blocks)} blocks")
        return blocks

    def _split_code_content(self, content: str, max_length: int = 1900) -> List[str]:
        """
        Split long code content into chunks at line boundaries.

        Args:
            content: Code content to split
            max_length: Maximum length per chunk

        Returns:
            List of code chunks
        """
        lines = content.split('\n')
        chunks = []
        current_chunk = []
        current_length = 0

        for line in lines:
            line_length = len(line) + 1  # +1 for newline

            # If single line exceeds max_length, split it
            if line_length > max_length:
                if current_chunk:
                    chunks.append('\n'.join(current_chunk))
                    current_chunk = []
                    current_length = 0

                # Split the long line into chunks
                for i in range(0, len(line), max_length):
                    chunks.append(line[i:i + max_length])
                continue

            # If adding this line would exceed max_length, start new chunk
            if current_length + line_length > max_length:
                chunks.append('\n'.join(current_chunk))
                current_chunk = [line]
                current_length = line_length
            else:
                current_chunk.append(line)
                current_length += line_length

        if current_chunk:
            chunks.append('\n'.join(current_chunk))

        return chunks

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

    def _replace_image_syntax(
        self,
        content: str,
        images: List[ImageRef],
        upload_map: Dict[str, str]
    ) -> str:
        """
        Replace Obsidian image syntax with placeholder markers.

        Converts ![[image.png]] to special markers that will be converted
        to Notion image blocks after markdown parsing.

        Args:
            content: Markdown content with image references
            images: List of ImageRef objects from parser
            upload_map: Mapping of local paths to Notion upload IDs

        Returns:
            Content with image syntax replaced by markers
        """
        # Create a map of image filenames to upload IDs
        # IMPORTANT: upload_map uses resolved_path as key, so we need to map
        # file_name -> resolved_path -> upload_id
        image_upload_map = {}
        for img_ref in images:
            if img_ref.resolved_path and img_ref.resolved_path in upload_map:
                # Map both the filename and any path variations
                image_upload_map[img_ref.file_name] = upload_map[img_ref.resolved_path]
                # Also map the full path in case it's referenced that way
                image_upload_map[img_ref.resolved_path] = upload_map[img_ref.resolved_path]
                logger.debug(f"Mapped image: {img_ref.file_name} -> {upload_map[img_ref.resolved_path]}")

        logger.debug(f"Built image_upload_map with {len(image_upload_map)} entries")
        logger.debug(f"Image filenames: {[img.file_name for img in images]}")

        def replace_image(match):
            image_filename = match.group(1)
            logger.debug(f"Trying to replace image: {image_filename}")

            # Try exact match first
            if image_filename in image_upload_map:
                file_id = image_upload_map[image_filename]
                logger.debug(f"Found exact match: {image_filename} -> {file_id}")
                # Use a special marker that will be converted to image block
                # Use a format that markdown-it won't interpret as formatting
                return f"\n\n[NOTION-IMAGE:{file_id}]\n\n"

            # Try to find by checking if any resolved_path ends with this filename
            for img_ref in images:
                if img_ref.file_name == image_filename and img_ref.resolved_path in upload_map:
                    file_id = upload_map[img_ref.resolved_path]
                    logger.debug(f"Found via fallback: {image_filename} -> {file_id}")
                    # Use a special marker that will be converted to image block
                    return f"\n\n[NOTION-IMAGE:{file_id}]\n\n"

            # Image not found, keep as text
            logger.warning(f"Image not found in upload_map: {image_filename}")
            return f"[Image not found: {image_filename}]"

        # Pattern 1: Obsidian wikilink format ![[image.png]]
        pattern1 = r'!\[\[([^\]]+)\]\]'
        content = re.sub(pattern1, replace_image, content)

        # Pattern 2: Standard markdown format ![alt](image.jpg)
        pattern2 = r'!\[([^\]]*)\]\(([^\)]+)\)'

        def replace_markdown_image(match):
            alt_text = match.group(1)  # Not used, but captured
            image_path = match.group(2)
            # Extract just the filename from the path
            image_filename = image_path.split('/')[-1]

            # Create a mock match object that replace_image expects
            class MockMatch:
                def group(self, n):
                    return image_filename

            return replace_image(MockMatch())

        content = re.sub(pattern2, replace_markdown_image, content)

        return content

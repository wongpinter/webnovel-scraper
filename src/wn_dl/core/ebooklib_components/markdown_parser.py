"""
Markdown parser for EbookLib EPUB generator.

This module handles parsing of markdown files with YAML frontmatter,
extracting chapters, metadata, and content structure for EPUB generation.
"""

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


@dataclass
class ParsedChapter:
    """Represents a parsed chapter from markdown."""

    title: str
    content: str
    anchor: str
    chapter_number: int


@dataclass
class ParsedMarkdownData:
    """Represents parsed markdown file data."""

    metadata: Dict[str, Any]
    chapters: List[ParsedChapter]
    title_page_content: Optional[str] = None
    toc_content: Optional[str] = None


class MarkdownParser:
    """
    Parser for markdown files with YAML frontmatter and chapter structure.

    Handles the specific format used by the web novel scraper, including
    YAML metadata, title pages, table of contents, and chapter boundaries.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize markdown parser with configuration.

        Args:
            config: Parser configuration
        """
        self.config = config
        self.epub_config = config.get("epub", {})
        self.chapter_level = self.epub_config.get("chapter_level", 2)

        logger.debug(
            f"MarkdownParser initialized with chapter_level: {self.chapter_level}"
        )

    def parse_markdown_file(self, markdown_file: str) -> Optional[ParsedMarkdownData]:
        """
        Parse markdown file and extract structure.

        Args:
            markdown_file: Path to markdown file

        Returns:
            Parsed markdown data or None if failed
        """
        try:
            markdown_path = Path(markdown_file)
            if not markdown_path.exists():
                logger.error(f"Markdown file not found: {markdown_file}")
                return None

            # Read file content
            with open(markdown_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Parse YAML frontmatter
            metadata = self._extract_yaml_frontmatter(content)
            if not metadata:
                logger.error("Failed to extract YAML frontmatter")
                return None

            # Remove YAML frontmatter from content
            content_without_yaml = self._remove_yaml_frontmatter(content)

            # Split content into sections
            sections = self._split_content_sections(content_without_yaml)

            # Extract chapters
            chapters = self._extract_chapters(sections.get("chapters", ""))

            if not chapters:
                logger.warning("No chapters found in markdown file")

            parsed_data = ParsedMarkdownData(
                metadata=metadata,
                chapters=chapters,
                title_page_content=sections.get("title_page"),
                toc_content=sections.get("toc"),
            )

            logger.info(
                f"Successfully parsed markdown file: {len(chapters)} chapters found"
            )
            return parsed_data

        except Exception as e:
            logger.error(f"Error parsing markdown file: {e}")
            return None

    def _extract_yaml_frontmatter(self, content: str) -> Optional[Dict[str, Any]]:
        """
        Extract YAML frontmatter from markdown content.

        Args:
            content: Full markdown content

        Returns:
            Parsed YAML metadata or None if failed
        """
        try:
            # Look for YAML frontmatter between --- markers
            yaml_pattern = r"^---\s*\n(.*?)\n---\s*\n"
            match = re.match(yaml_pattern, content, re.DOTALL)

            if not match:
                logger.error("No YAML frontmatter found")
                return None

            yaml_content = match.group(1)
            metadata = yaml.safe_load(yaml_content)

            if not isinstance(metadata, dict):
                logger.error("YAML frontmatter is not a dictionary")
                return None

            logger.debug(f"Extracted metadata keys: {list(metadata.keys())}")
            return metadata

        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML frontmatter: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error extracting YAML: {e}")
            return None

    def _remove_yaml_frontmatter(self, content: str) -> str:
        """
        Remove YAML frontmatter from content.

        Args:
            content: Full markdown content

        Returns:
            Content without YAML frontmatter
        """
        yaml_pattern = r"^---\s*\n.*?\n---\s*\n"
        return re.sub(yaml_pattern, "", content, flags=re.DOTALL)

    def _split_content_sections(self, content: str) -> Dict[str, str]:
        """
        Split content into title page, TOC, and chapters sections.

        Args:
            content: Markdown content without YAML frontmatter

        Returns:
            Dictionary with content sections
        """
        sections = {}

        # Look for main title (H1)
        title_match = re.search(r"^# (.+?)$", content, re.MULTILINE)
        if title_match:
            title_start = title_match.start()

            # Look for Table of Contents
            toc_match = re.search(r"^# Table of Contents\s*$", content, re.MULTILINE)
            if toc_match:
                toc_start = toc_match.start()
                sections["title_page"] = content[title_start:toc_start].strip()

                # Find where chapters start (first H2 after TOC)
                chapters_match = re.search(r"^## ", content[toc_start:], re.MULTILINE)
                if chapters_match:
                    chapters_start = toc_start + chapters_match.start()
                    sections["toc"] = content[toc_start:chapters_start].strip()
                    sections["chapters"] = content[chapters_start:].strip()
                else:
                    sections["toc"] = content[toc_start:].strip()
                    sections["chapters"] = ""
            else:
                # No TOC found, look for first chapter
                chapters_match = re.search(r"^## ", content[title_start:], re.MULTILINE)
                if chapters_match:
                    chapters_start = title_start + chapters_match.start()
                    sections["title_page"] = content[title_start:chapters_start].strip()
                    sections["chapters"] = content[chapters_start:].strip()
                else:
                    sections["title_page"] = content[title_start:].strip()
                    sections["chapters"] = ""
        else:
            # No main title found, assume everything is chapters
            sections["chapters"] = content.strip()

        return sections

    def _extract_chapters(self, chapters_content: str) -> List[ParsedChapter]:
        """
        Extract individual chapters from chapters content.

        Args:
            chapters_content: Content containing all chapters

        Returns:
            List of parsed chapters
        """
        chapters = []

        if not chapters_content.strip():
            return chapters

        # Split by chapter headings (H2)
        chapter_pattern = r"^## (.+?)(?=\{#(.+?)\})?$"
        chapter_splits = re.split(r"^## ", chapters_content, flags=re.MULTILINE)

        # First split is usually empty or content before first chapter
        if chapter_splits and not chapter_splits[0].strip():
            chapter_splits = chapter_splits[1:]

        chapter_number = 1
        for chapter_text in chapter_splits:
            if not chapter_text.strip():
                continue

            # Extract title and anchor from first line
            lines = chapter_text.split("\n", 1)
            if not lines:
                continue

            title_line = lines[0].strip()
            content = lines[1] if len(lines) > 1 else ""

            # Parse title and anchor
            title, anchor = self._parse_chapter_title_and_anchor(title_line)

            if not title:
                logger.warning(f"Skipping chapter with empty title: {title_line}")
                continue

            # Clean up content
            content = self._clean_chapter_content(content)

            chapter = ParsedChapter(
                title=title,
                content=content,
                anchor=anchor or f"chapter-{chapter_number}",
                chapter_number=chapter_number,
            )

            chapters.append(chapter)
            chapter_number += 1

        logger.debug(f"Extracted {len(chapters)} chapters")
        return chapters

    def _parse_chapter_title_and_anchor(
        self, title_line: str
    ) -> tuple[str, Optional[str]]:
        """
        Parse chapter title and anchor from title line.

        Args:
            title_line: Chapter title line (may include anchor)

        Returns:
            Tuple of (title, anchor)
        """
        # Look for anchor pattern: Title {#anchor}
        anchor_pattern = r"^(.+?)\s*\{#(.+?)\}\s*$"
        match = re.match(anchor_pattern, title_line)

        if match:
            title = match.group(1).strip()
            anchor = match.group(2).strip()
            return title, anchor
        else:
            # No anchor found, use title as-is
            return title_line.strip(), None

    def _clean_chapter_content(self, content: str) -> str:
        """
        Clean and format chapter content.

        Args:
            content: Raw chapter content

        Returns:
            Cleaned chapter content
        """
        if not content:
            return ""

        # Remove Pandoc-specific markup
        content = self._remove_pandoc_markup(content)

        # Remove excessive whitespace
        content = re.sub(r"\n\s*\n\s*\n", "\n\n", content)

        # Remove trailing whitespace from lines
        lines = [line.rstrip() for line in content.split("\n")]
        content = "\n".join(lines)

        # Remove leading/trailing whitespace
        content = content.strip()

        return content

    def _remove_pandoc_markup(self, content: str) -> str:
        """
        Remove Pandoc-specific markup that shouldn't appear in EbookLib EPUB.

        Args:
            content: Content with potential Pandoc markup

        Returns:
            Cleaned content without Pandoc markup
        """
        # Remove Pandoc div blocks: ::: {.class} and :::
        content = re.sub(r":::\s*\{[^}]*\}\s*\n?", "", content)
        content = re.sub(r":::\s*\n?", "", content)

        # Remove \newpage commands
        content = re.sub(r"\\\\newpage\s*\n?", "", content)

        # Remove Pandoc-style page breaks
        content = re.sub(r"\\\\pagebreak\s*\n?", "", content)

        # Remove Pandoc-style line breaks
        content = re.sub(r"\\\\\\\\\s*\n?", "\n", content)

        # Remove Pandoc metadata blocks that might have leaked through
        content = re.sub(r"^---\s*\n.*?\n---\s*\n", "", content, flags=re.MULTILINE | re.DOTALL)

        # Remove empty lines that might have been left behind
        content = re.sub(r"\n\s*\n\s*\n", "\n\n", content)

        return content

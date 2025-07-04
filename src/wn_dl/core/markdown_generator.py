"""
Markdown generation module for EPUB creation.

This module generates EPUB-optimized markdown with proper metadata and formatting.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from ..utils import clean_filename, create_safe_directory
from .models import ChapterData, NovelMetadata

logger = logging.getLogger(__name__)


class MarkdownGenerator:
    """
    Generates EPUB-optimized markdown from novel data.

    Creates markdown files with YAML front matter suitable for Pandoc EPUB generation.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize markdown generator with configuration.

        Args:
            config: Markdown generation configuration
        """
        self.config = config
        self.epub_config = config.get("epub", {})
        self.chapter_level = self.epub_config.get("chapter_level", 2)
        self.include_toc = self.epub_config.get("include_toc", True)
        self.add_page_breaks = config.get("output", {}).get("add_page_breaks", True)

        logger.debug(
            f"MarkdownGenerator initialized with chapter_level: {self.chapter_level}"
        )

    def generate_markdown(
        self,
        metadata: NovelMetadata,
        chapters: List[ChapterData],
        output_dir: Path,
        cover_path: Optional[str] = None,
    ) -> Optional[str]:
        """
        Generate complete markdown file for the novel.

        Args:
            metadata: Novel metadata
            chapters: List of chapter data
            output_dir: Directory to save markdown file
            cover_path: Optional path to cover image

        Returns:
            Path to generated markdown file or None if failed
        """
        try:
            # Create output directory
            if not create_safe_directory(output_dir):
                logger.error(f"Failed to create output directory: {output_dir}")
                return None

            # Generate filename
            filename = self._generate_filename(metadata.title)
            output_path = output_dir / filename

            # Generate markdown content
            content = self._build_markdown_content(metadata, chapters, cover_path)

            # Write to file
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)

            logger.info(f"Generated markdown file: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error generating markdown: {e}")
            return None

    def save_individual_chapter(
        self,
        chapter: ChapterData,
        output_dir: Path,
        sequence_number: int,
    ) -> Optional[str]:
        """
        Save a single chapter as an individual markdown file.

        Args:
            chapter: Chapter data to save
            output_dir: Directory to save chapter file
            sequence_number: Sequential chapter number

        Returns:
            Path to saved chapter file or None if failed
        """
        try:
            # Create chapters subdirectory
            chapters_dir = output_dir / "chapters"
            if not create_safe_directory(chapters_dir):
                logger.error(f"Failed to create chapters directory: {chapters_dir}")
                return None

            # Generate chapter filename
            chapter_filename = f"chapter_{sequence_number:03d}.md"
            chapter_path = chapters_dir / chapter_filename

            # Generate chapter markdown
            chapter_markdown = self._generate_chapter_markdown(chapter, sequence_number)

            # Write chapter file
            with open(chapter_path, "w", encoding="utf-8") as f:
                f.write(chapter_markdown)

            logger.debug(f"Saved chapter file: {chapter_path}")
            return str(chapter_path)

        except Exception as e:
            logger.error(f"Error saving individual chapter: {e}")
            return None

    def compile_from_individual_chapters(
        self,
        metadata: NovelMetadata,
        output_dir: Path,
        cover_path: Optional[str] = None,
    ) -> Optional[str]:
        """
        Compile a complete markdown file from individual chapter files.

        Args:
            metadata: Novel metadata
            output_dir: Directory containing chapter files
            cover_path: Optional path to cover image

        Returns:
            Path to compiled markdown file or None if failed
        """
        try:
            chapters_dir = output_dir / "chapters"
            if not chapters_dir.exists():
                logger.error(f"Chapters directory not found: {chapters_dir}")
                return None

            # Find all chapter files
            chapter_files = sorted(chapters_dir.glob("chapter_*.md"))
            if not chapter_files:
                logger.error(f"No chapter files found in: {chapters_dir}")
                return None

            # Generate main filename
            filename = self._generate_filename(metadata.title)
            output_path = output_dir / filename

            # Build content parts
            content_parts = []

            # Add YAML front matter
            content_parts.append(self._generate_yaml_frontmatter(metadata, cover_path))

            # Add title page
            content_parts.append(self._generate_title_page(metadata))

            # Add table of contents placeholder (will be updated with actual chapters)
            if self.include_toc:
                content_parts.append("# Table of Contents\n")

            # Read and append all chapter files
            for chapter_file in chapter_files:
                try:
                    with open(chapter_file, "r", encoding="utf-8") as f:
                        chapter_content = f.read().strip()
                        content_parts.append(chapter_content)
                except Exception as e:
                    logger.warning(f"Failed to read chapter file {chapter_file}: {e}")
                    continue

            # Combine all content
            complete_content = "\n\n".join(content_parts)

            # Write compiled file
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(complete_content)

            logger.info(
                f"Compiled markdown from {len(chapter_files)} chapter files: {output_path}"
            )
            return str(output_path)

        except Exception as e:
            logger.error(f"Error compiling from individual chapters: {e}")
            return None

    def get_existing_chapter_files(self, output_dir: Path) -> List[int]:
        """
        Get list of existing chapter sequence numbers.

        Args:
            output_dir: Directory to check for chapter files

        Returns:
            List of sequence numbers for existing chapter files
        """
        try:
            chapters_dir = output_dir / "chapters"
            if not chapters_dir.exists():
                return []

            existing_chapters = []
            for chapter_file in chapters_dir.glob("chapter_*.md"):
                try:
                    # Extract sequence number from filename
                    filename = chapter_file.stem  # Remove .md extension
                    sequence_str = filename.split("_")[1]  # Get number part
                    sequence_num = int(sequence_str)
                    existing_chapters.append(sequence_num)
                except (IndexError, ValueError):
                    logger.warning(f"Invalid chapter filename format: {chapter_file}")
                    continue

            return sorted(existing_chapters)

        except Exception as e:
            logger.error(f"Error checking existing chapter files: {e}")
            return []

    def chapter_file_exists(self, output_dir: Path, sequence_number: int) -> bool:
        """
        Check if a specific chapter file already exists.

        Args:
            output_dir: Directory to check
            sequence_number: Chapter sequence number

        Returns:
            True if chapter file exists
        """
        chapters_dir = output_dir / "chapters"
        chapter_filename = f"chapter_{sequence_number:03d}.md"
        chapter_path = chapters_dir / chapter_filename
        return chapter_path.exists()

    def _build_markdown_content(
        self,
        metadata: NovelMetadata,
        chapters: List[ChapterData],
        cover_path: Optional[str] = None,
    ) -> str:
        """
        Build complete markdown content.

        Args:
            metadata: Novel metadata
            chapters: List of chapter data
            cover_path: Optional path to cover image

        Returns:
            Complete markdown content
        """
        content_parts = []

        # Add YAML front matter
        content_parts.append(self._generate_yaml_frontmatter(metadata, cover_path))

        # Add title page
        content_parts.append(self._generate_title_page(metadata))

        # Add table of contents if enabled
        if self.include_toc:
            content_parts.append(self._generate_toc(chapters))

        # Add chapters
        for i, chapter in enumerate(chapters):
            content_parts.append(self._generate_chapter_markdown(chapter, i + 1))

        return "\n\n".join(content_parts)

    def _generate_yaml_frontmatter(
        self, metadata: NovelMetadata, cover_path: Optional[str] = None
    ) -> str:
        """
        Generate YAML front matter for Pandoc.

        Args:
            metadata: Novel metadata
            cover_path: Optional path to cover image

        Returns:
            YAML front matter string
        """
        # Build metadata dictionary
        yaml_data = {
            "title": metadata.title,
            "author": metadata.author,
            "description": metadata.description,
            "language": "en",
            "rights": f"© {metadata.author}",
            "publisher": metadata.provider or "Web Novel Scraper",
        }

        # Add optional metadata
        if metadata.genres:
            yaml_data["subject"] = ", ".join(metadata.genres)

        if metadata.publication_date:
            yaml_data["date"] = metadata.publication_date.strftime("%Y-%m-%d")
        else:
            yaml_data["date"] = datetime.now().strftime("%Y-%m-%d")

        # Add cover image if available
        if cover_path:
            yaml_data["cover-image"] = cover_path

        # Add EPUB-specific settings
        yaml_data.update(
            {
                "epub-chapter-level": self.chapter_level,
                "toc-depth": 2,
                "epub-css": "novel.css",
            }
        )

        # Convert to YAML string
        yaml_str = yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True)

        return f"---\n{yaml_str}---"

    def _generate_title_page(self, metadata: NovelMetadata) -> str:
        """
        Generate title page content.

        Args:
            metadata: Novel metadata

        Returns:
            Title page markdown
        """
        parts = []

        # Main title
        parts.append(f"# {metadata.title}")
        parts.append("")

        # Author
        parts.append(f"**Author:** {metadata.author}")
        parts.append("")

        # Status
        if metadata.status:
            status_text = metadata.status.value.title()
            parts.append(f"**Status:** {status_text}")
            parts.append("")

        # Genres
        if metadata.genres:
            genres_text = ", ".join(metadata.genres)
            parts.append(f"**Genres:** {genres_text}")
            parts.append("")

        # Rating
        if metadata.rating:
            rating_text = f"{metadata.rating}/10"
            if metadata.rating_count:
                rating_text += f" ({metadata.rating_count:,} ratings)"
            parts.append(f"**Rating:** {rating_text}")
            parts.append("")

        # Description
        if metadata.description:
            parts.append("## Description")
            parts.append("")
            parts.append(metadata.description)
            parts.append("")

        # Tags
        if metadata.tags:
            parts.append("## Tags")
            parts.append("")
            tags_text = ", ".join(metadata.tags)
            parts.append(tags_text)
            parts.append("")

        # Alternative names
        if metadata.alternative_names:
            parts.append("## Alternative Names")
            parts.append("")
            alt_names_text = ", ".join(metadata.alternative_names)
            parts.append(alt_names_text)
            parts.append("")

        # Source
        parts.append(f"**Source:** [{metadata.provider}]({metadata.source_url})")
        parts.append("")

        # Page break
        if self.add_page_breaks:
            parts.append("\\newpage")

        return "\n".join(parts)

    def _generate_toc(self, chapters: List[ChapterData]) -> str:
        """
        Generate table of contents.

        Args:
            chapters: List of chapter data

        Returns:
            Table of contents markdown
        """
        parts = []

        parts.append("# Table of Contents")
        parts.append("")

        for i, chapter in enumerate(chapters):
            chapter_num = chapter.chapter_number or (i + 1)
            # Create anchor link
            anchor = self._create_anchor(chapter.title)
            parts.append(
                f"{i + 1}. [Chapter {chapter_num}: {chapter.title}](#{anchor})"
            )

        parts.append("")

        # Page break
        if self.add_page_breaks:
            parts.append("\\newpage")

        return "\n".join(parts)

    def _generate_chapter_markdown(
        self, chapter: ChapterData, sequence_number: int
    ) -> str:
        """
        Generate markdown for a single chapter.

        Args:
            chapter: Chapter data
            sequence_number: Sequential chapter number

        Returns:
            Chapter markdown
        """
        parts = []

        # Chapter heading
        chapter_num = chapter.chapter_number or sequence_number
        heading_level = "#" * self.chapter_level

        # Create heading with anchor
        anchor = self._create_anchor(chapter.title)
        parts.append(
            f"{heading_level} Chapter {chapter_num}: {chapter.title} {{#{anchor}}}"
        )
        parts.append("")

        # Chapter content
        content = self._format_chapter_content(chapter.content)
        parts.append(content)
        parts.append("")

        # Page break (except for last chapter)
        if self.add_page_breaks:
            parts.append("\\newpage")

        return "\n".join(parts)

    def _format_chapter_content(self, content: str) -> str:
        """
        Format chapter content for enhanced EPUB markdown.

        Args:
            content: Raw chapter content

        Returns:
            Formatted content with enhanced structure
        """
        # Split into paragraphs
        paragraphs = content.split("\n\n")

        formatted_paragraphs = []
        first_paragraph = True

        for paragraph in paragraphs:
            # Clean up paragraph
            paragraph = paragraph.strip()
            if not paragraph:
                continue

            # Handle special formatting
            paragraph = self._apply_text_formatting(paragraph)

            # Handle scene breaks
            if self._is_scene_break(paragraph):
                formatted_paragraphs.append('<hr class="scene-break"/>')
                first_paragraph = True  # Next paragraph should be first-paragraph
                continue

            # Add first-paragraph class for proper indentation
            if first_paragraph:
                paragraph = f'<p class="first-paragraph">{paragraph}</p>'
                first_paragraph = False
            else:
                # Regular paragraph - let CSS handle indentation
                paragraph = f"<p>{paragraph}</p>"

            formatted_paragraphs.append(paragraph)

        return "\n\n".join(formatted_paragraphs)

    def _is_scene_break(self, paragraph: str) -> bool:
        """
        Check if paragraph represents a scene break.

        Args:
            paragraph: Paragraph text to check

        Returns:
            True if paragraph is a scene break
        """
        # Common scene break patterns
        scene_break_patterns = [
            "***",
            "* * *",
            "---",
            "- - -",
            "~~~",
            "~ ~ ~",
            "◊ ◊ ◊",
            "◆ ◆ ◆",
            "▪ ▪ ▪",
            "■ ■ ■",
        ]

        stripped = paragraph.strip()
        return stripped in scene_break_patterns or (
            len(stripped) <= 10
            and all(c in "*-~◊◆▪■ " for c in stripped)
            and len(set(stripped.replace(" ", ""))) <= 2
        )

    def _apply_text_formatting(self, text: str) -> str:
        """
        Apply enhanced text formatting for EPUB.

        Args:
            text: Text to format

        Returns:
            Formatted text with enhanced typography
        """
        # Handle dialogue formatting
        text = self._format_dialogue(text)

        # Handle emphasis and strong text
        text = self._format_emphasis(text)

        # Handle special characters and typography
        text = self._format_typography(text)

        return text

    def _format_dialogue(self, text: str) -> str:
        """
        Format dialogue with proper quotation marks.

        Args:
            text: Text to format

        Returns:
            Text with formatted dialogue
        """
        # Replace straight quotes with curly quotes for better typography
        # This is a simple implementation - could be enhanced
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace("'", "'").replace("'", "'")

        return text

    def _format_emphasis(self, text: str) -> str:
        """
        Format emphasis and strong text.

        Args:
            text: Text to format

        Returns:
            Text with formatted emphasis
        """
        # Convert markdown-style emphasis to HTML for better control
        import re

        # Bold text (**text** or __text__)
        text = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"__(.*?)__", r"<strong>\1</strong>", text)

        # Italic text (*text* or _text_)
        text = re.sub(r"\*(.*?)\*", r"<em>\1</em>", text)
        text = re.sub(r"_(.*?)_", r"<em>\1</em>", text)

        return text

    def _format_typography(self, text: str) -> str:
        """
        Apply typographic enhancements.

        Args:
            text: Text to format

        Returns:
            Text with enhanced typography
        """
        # Em dashes
        text = text.replace("--", "—")

        # Ellipsis
        text = text.replace("...", "…")

        # Non-breaking spaces before certain punctuation
        text = text.replace(" !", " !")
        text = text.replace(" ?", " ?")
        text = text.replace(" :", " :")
        text = text.replace(" ;", " ;")

        return text

    def _create_anchor(self, title: str) -> str:
        """
        Create anchor link from title.

        Args:
            title: Chapter title

        Returns:
            Anchor string
        """
        # Convert to lowercase and replace spaces with hyphens
        anchor = title.lower()
        anchor = "".join(c if c.isalnum() or c.isspace() else "" for c in anchor)
        anchor = anchor.replace(" ", "-")

        # Remove multiple hyphens
        while "--" in anchor:
            anchor = anchor.replace("--", "-")

        return anchor.strip("-")

    def _generate_filename(self, title: str) -> str:
        """
        Generate filename for markdown file.

        Args:
            title: Novel title

        Returns:
            Generated filename
        """
        base_name = clean_filename(title)
        return f"{base_name}.md"

    def generate_statistics(self, chapters: List[ChapterData]) -> Dict[str, Any]:
        """
        Generate statistics about the novel.

        Args:
            chapters: List of chapter data

        Returns:
            Statistics dictionary
        """
        total_words = sum(chapter.word_count or 0 for chapter in chapters)
        total_chars = sum(chapter.character_count or 0 for chapter in chapters)

        # Calculate average chapter length
        chapter_word_counts = [
            chapter.word_count for chapter in chapters if chapter.word_count
        ]
        avg_words_per_chapter = (
            sum(chapter_word_counts) / len(chapter_word_counts)
            if chapter_word_counts
            else 0
        )

        # Estimate reading time (average 200 words per minute)
        reading_time_minutes = total_words / 200 if total_words > 0 else 0
        reading_time_hours = reading_time_minutes / 60

        return {
            "total_chapters": len(chapters),
            "total_words": total_words,
            "total_characters": total_chars,
            "average_words_per_chapter": round(avg_words_per_chapter),
            "estimated_reading_time_minutes": round(reading_time_minutes),
            "estimated_reading_time_hours": round(reading_time_hours, 1),
        }

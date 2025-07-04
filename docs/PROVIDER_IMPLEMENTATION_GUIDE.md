# Provider Implementation Guide

This guide provides comprehensive rules, patterns, and conventions for implementing new providers in the wn-dl application.

## Table of Contents

1. [Overview](#overview)
2. [Provider Structure](#provider-structure)
3. [Implementation Steps](#implementation-steps)
4. [HTML Analysis Guidelines](#html-analysis-guidelines)
5. [Configuration Patterns](#configuration-patterns)
6. [Scraper Implementation](#scraper-implementation)
7. [Testing and Validation](#testing-and-validation)
8. [Best Practices](#best-practices)

## Overview

A provider is a module that handles scraping from a specific web novel platform. Each provider consists of:

* **Scraper Class**: Inherits from `BaseNovelScraper` and implements platform-specific logic
* **Configuration File**: YAML file defining selectors, settings, and behavior
* **Registration**: Automatic registration with the provider registry

## Provider Structure

### Directory Layout

```
src/wn_dl/providers/
├── __init__.py                 # Provider registration
├── registry.py                 # Provider registry system
├── [provider_name]/
│   ├── __init__.py            # Provider module init
│   └── scraper.py             # Scraper implementation
└── config/
    └── [provider_name]-provider.yaml  # Configuration file
```

### Required Files

1. **Scraper Implementation** (`src/wn_dl/providers/[provider_name]/scraper.py`)
2. **Configuration File** (`config/[provider_name]-provider.yaml`)
3. **Module Init** (`src/wn_dl/providers/[provider_name]/__init__.py`)
4. **Registration** (update `src/wn_dl/providers/__init__.py`)

## Implementation Steps

### Step 1: HTML Analysis

Before implementing a provider, thoroughly analyze the target website's HTML structure:

#### Novel Page Analysis

```html
<!-- Example: Analyze the main novel page -->
<div class="novel-info">
    <h1 class="novel-title">Novel Title</h1>
    <div class="author">By: Author Name</div>
    <div class="description">Novel description...</div>
    <img class="cover" src="cover.jpg" alt="Cover">
    <div class="genres">
        <a href="/genre/fantasy">Fantasy</a>
        <a href="/genre/action">Action</a>
    </div>
    <div class="status">Status: Ongoing</div>
    <div class="rating">Rating: 4.5/5</div>
</div>
```

#### Chapter List Analysis

```html
<!-- Example: Chapter list structure -->
<div class="chapter-list">
    <ul>
        <li><a href="/chapter-1">Chapter 1: Beginning</a></li>
        <li><a href="/chapter-2">Chapter 2: Journey</a></li>
    </ul>
</div>

<!-- Or AJAX-loaded chapters -->
<div id="chapters-container" data-ajax-url="/ajax/chapters">
    <!-- Chapters loaded dynamically -->
</div>
```

#### Chapter Content Analysis

```html
<!-- Example: Chapter page structure -->
<div class="chapter-header">
    <h1 class="chapter-title">Chapter 1: Beginning</h1>
</div>
<div class="chapter-content">
    <p>Chapter content paragraph 1...</p>
    <p>Chapter content paragraph 2...</p>
</div>
```

### Step 2: Create Configuration File

Create `config/[provider_name]-provider.yaml` :

```yaml
# Provider identification
provider:
  name: "ProviderName"
  base_url: "https://example.com"
  description: "Provider for example.com web novels"

# Request settings
request:
  rate_limit_delay: 1.0
  max_retries: 3
  timeout: 30
  user_agent: "Mozilla/5.0 (compatible; wn-dl)"
  headers:
    Accept: "text/html,application/xhtml+xml"
    Accept-Language: "en-US,en;q=0.9"

# CSS selectors for content extraction
selectors:
  # Novel metadata selectors
  title: "h1.novel-title"
  author: ".author a"
  description: ".description"
  cover_image: ".cover img"
  genres: ".genres a"
  tags: ".tags a"
  status: ".status"
  rating: ".rating .score"
  rating_count: ".rating .count"
  
  # Chapter discovery selectors
  chapter_list: ".chapter-list a"
  chapter_list_alt: "#chapters a"
  
  # Chapter content selectors
  chapter_title: ".chapter-title"
  chapter_content: ".chapter-content"
  chapter_number: ".chapter-number"

# Chapter discovery settings
chapter_discovery:
  discovery_method: "static"  # Options: static, ajax, pagination
  
  # AJAX settings (if needed)
  ajax:
    enabled: false
    endpoint: "/ajax/chapters"
    method: "POST"
    data:
      novel_id: "{novel_id}"
    
  # Pagination settings (if needed)
  pagination:
    enabled: false
    next_page_selector: ".pagination .next"
    max_pages: 100

# Content processing settings
content_processing:
  # Text cleaning rules
  remove_selectors:
    - ".ads"
    - ".navigation"
    - ".comments"
  
  # Content transformations
  transformations:
    - type: "remove_empty_paragraphs"
    - type: "normalize_whitespace"
    - type: "fix_encoding"

# Rate limiting and behavior
rate_limiting:
  requests_per_minute: 30
  burst_limit: 5
  backoff_factor: 2.0

# Error handling
error_handling:
  max_consecutive_failures: 5
  retry_delay: 5.0
  skip_on_error: false

# Output formatting
output:
  # Chapter title formatting
  chapter_title_format: "title_only"
  
  # Content formatting
  preserve_formatting: true
  clean_html: true
```

### Step 3: Implement Scraper Class

Create `src/wn_dl/providers/[provider_name]/scraper.py` :

```python
"""
[ProviderName] scraper implementation.

This module provides a concrete scraper for [ProviderName] ([domain]).
"""

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from ...core.base_scraper import BaseNovelScraper
from ...core.models import ChapterData, NovelMetadata, NovelStatus

logger = logging.getLogger(__name__)

class ProviderNameScraper(BaseNovelScraper):
    """
    Scraper implementation for [ProviderName] ([domain]).

    Handles extraction of novel metadata and chapter content from [ProviderName] pages.
    """

    def get_provider_name(self) -> str:
        """Get the provider name."""
        return "ProviderName"

    async def get_novel_metadata(self, novel_url: str) -> Optional[NovelMetadata]:
        """
        Extract novel metadata from [ProviderName] novel page.

        Args:
            novel_url: URL of the novel's main page

        Returns:
            NovelMetadata object or None if extraction failed
        """
        if not self._validate_url(novel_url):
            logger.error(f"Invalid URL for {self.get_provider_name()}: {novel_url}")
            return None

        soup = await self._get_soup(novel_url)
        if soup is None:
            logger.error(f"Failed to fetch novel page: {novel_url}")
            return None

        try:
            # Extract basic metadata
            title = self._extract_title(soup)
            author = self._extract_author(soup)
            description = self._extract_description(soup)
            
            # Extract additional metadata
            cover_url = self._extract_cover_url(soup, novel_url)
            genres = self._extract_genres(soup)
            tags = self._extract_tags(soup)
            status = self._extract_status(soup)
            rating = self._extract_rating(soup)
            rating_count = self._extract_rating_count(soup)
            
            # Create metadata object
            metadata = NovelMetadata(
                title=title,
                author=author,
                description=description,
                source_url=novel_url,
                cover_url=cover_url,
                genres=genres,
                tags=tags,
                status=status,
                rating=rating,
                rating_count=rating_count,
                provider=self.get_provider_name()
            )
            
            logger.info(f"Successfully extracted metadata for: {title}")
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting novel metadata from {novel_url}: {e}")
            return None

    async def get_chapter_list(self, novel_url: str) -> List[Dict[str, str]]:
        """
        Get list of all available chapters.

        Args:
            novel_url: URL of the novel's main page

        Returns:
            List of dictionaries containing chapter info (title, url, number)
        """
        # Implementation depends on the site's chapter discovery method
        discovery_method = self.config.get("chapter_discovery", {}).get("discovery_method", "static")
        
        if discovery_method == "ajax":
            return await self._get_chapters_ajax(novel_url)
        elif discovery_method == "pagination":
            return await self._get_chapters_pagination(novel_url)
        else:
            return await self._get_chapters_static(novel_url)

    async def scrape_chapter_content(self, chapter_url: str) -> Optional[ChapterData]:
        """
        Extract content from a single chapter.

        Args:
            chapter_url: URL of the chapter page

        Returns:
            ChapterData object or None if extraction failed
        """
        soup = await self._get_soup(chapter_url)
        if soup is None:
            logger.error(f"Failed to fetch chapter page: {chapter_url}")
            return None
        
        try:
            # Extract chapter data
            title = self._extract_chapter_title(soup)
            content = self._extract_chapter_content(soup)
            
            if not content:
                logger.error(f"No content found in chapter: {chapter_url}")
                return None
            
            # Extract chapter number
            chapter_number = self._extract_chapter_number(title, chapter_url)
            
            chapter_data = ChapterData(
                title=title or "Untitled Chapter",
                content=content,
                url=chapter_url,
                chapter_number=chapter_number,
                is_cleaned=True,
            )
            
            # Calculate word count
            chapter_data.calculate_word_count()
            
            logger.debug(f"Successfully extracted chapter: {title}")
            return chapter_data
            
        except Exception as e:
            logger.error(f"Error extracting chapter content from {chapter_url}: {e}")
            return None

    # Helper methods for metadata extraction
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract novel title from soup."""
        selector = self.config.get("selectors", {}).get("title")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return "Unknown Title"

    def _extract_author(self, soup: BeautifulSoup) -> str:
        """Extract author name from soup."""
        selector = self.config.get("selectors", {}).get("author")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return "Unknown Author"

    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract novel description from soup."""
        selector = self.config.get("selectors", {}).get("description")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return ""

    def _extract_cover_url(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        """Extract cover image URL from soup."""
        selector = self.config.get("selectors", {}).get("cover_image")
        if selector:
            element = soup.select_one(selector)
            if element:
                cover_url = element.get('src') or element.get('content')
                if cover_url:
                    return urljoin(base_url, cover_url)
        return None

    def _extract_genres(self, soup: BeautifulSoup) -> List[str]:
        """Extract genres from soup."""
        selector = self.config.get("selectors", {}).get("genres")
        genres = []
        if selector:
            elements = soup.select(selector)
            for element in elements:
                genre = element.get_text(strip=True)
                if genre:
                    genres.append(genre)
        return genres

    def _extract_status(self, soup: BeautifulSoup) -> NovelStatus:
        """Extract novel status from soup."""
        selector = self.config.get("selectors", {}).get("status")
        if selector:
            element = soup.select_one(selector)
            if element:
                status_text = element.get_text(strip=True).lower()
                if "completed" in status_text or "finished" in status_text:
                    return NovelStatus.COMPLETED
                elif "ongoing" in status_text or "updating" in status_text:
                    return NovelStatus.ONGOING
                elif "hiatus" in status_text or "paused" in status_text:
                    return NovelStatus.HIATUS
        return NovelStatus.UNKNOWN

    async def _get_chapters_static(self, novel_url: str) -> List[Dict[str, str]]:
        """Get chapters from static HTML page."""
        soup = await self._get_soup(novel_url)
        if soup is None:
            return []

        chapters = []
        selector = self.config.get("selectors", {}).get("chapter_list")

        if selector:
            chapter_links = soup.select(selector)
            for i, link in enumerate(chapter_links):
                chapter_url = link.get('href')
                chapter_title = link.get_text(strip=True) or link.get('title', '')

                if chapter_url:
                    # Make URL absolute
                    if not chapter_url.startswith('http'):
                        chapter_url = urljoin(self.base_url, chapter_url)

                    # Extract chapter number
                    chapter_number = self._extract_chapter_number(chapter_title, chapter_url)

                    chapters.append({
                        'title': chapter_title,
                        'url': chapter_url,
                        'number': chapter_number or (i + 1),
                    })

        logger.info(f"Found {len(chapters)} chapters via static method")
        return chapters

    async def _get_chapters_ajax(self, novel_url: str) -> List[Dict[str, str]]:
        """Get chapters via AJAX request."""
        ajax_config = self.config.get("chapter_discovery", {}).get("ajax", {})
        if not ajax_config.get("enabled"):
            return await self._get_chapters_static(novel_url)

        # Extract novel ID from URL
        novel_id = self._extract_novel_id(novel_url)
        if not novel_id:
            logger.error("Could not extract novel ID for AJAX request")
            return []

        # Prepare AJAX request
        endpoint = ajax_config.get("endpoint", "")
        method = ajax_config.get("method", "GET").upper()
        data = ajax_config.get("data", {})

        # Replace placeholders in data
        for key, value in data.items():
            if isinstance(value, str) and "{novel_id}" in value:
                data[key] = value.replace("{novel_id}", str(novel_id))

        ajax_url = urljoin(self.base_url, endpoint)

        try:
            if method == "POST":
                response = await self._make_request(ajax_url, method="POST", data=data)
            else:
                response = await self._make_request(ajax_url, params=data)

            if not response:
                return []

            # Parse AJAX response
            soup = BeautifulSoup(response.text, 'lxml')
            chapters = []

            # Extract chapters from AJAX response
            chapter_links = soup.select('a[href*="/chapter"]')  # Adjust selector as needed

            for i, link in enumerate(chapter_links):
                chapter_url = link.get('href')
                chapter_title = link.get('title') or link.get_text(strip=True)

                if chapter_url and chapter_title:
                    # Make URL absolute
                    if not chapter_url.startswith('http'):
                        chapter_url = urljoin(self.base_url, chapter_url)

                    # Extract chapter number
                    chapter_number = self._extract_chapter_number(chapter_title, chapter_url)

                    chapters.append({
                        'title': chapter_title.strip(),
                        'url': chapter_url,
                        'number': chapter_number or (i + 1),
                    })

            logger.info(f"Found {len(chapters)} chapters via AJAX method")
            return chapters

        except Exception as e:
            logger.error(f"Error fetching chapters via AJAX: {e}")
            return []

    def _extract_novel_id(self, novel_url: str) -> Optional[str]:
        """Extract novel ID from URL."""
        # Common patterns for novel IDs
        patterns = [
            r'/novel/(\d+)',
            r'/book/(\d+)',
            r'/b/([^/]+)',
            r'/novel/([^/]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, novel_url)
            if match:
                return match.group(1)

        return None

    def _extract_chapter_number(self, title: str, url: str) -> Optional[int]:
        """Extract chapter number from title or URL."""
        # Try to extract from title first
        if title:
            # Common patterns: "Chapter 123", "Ch. 123", "123 - Title"
            patterns = [
                r'chapter\s*(\d+)',
                r'ch\.?\s*(\d+)',
                r'^(\d+)\s*[-:]',
                r'(\d+)',
            ]

            for pattern in patterns:
                match = re.search(pattern, title, re.IGNORECASE)
                if match:
                    try:
                        return int(match.group(1))
                    except ValueError:
                        continue

        # Try to extract from URL
        if url:
            patterns = [
                r'/chapter-(\d+)',
                r'/ch-(\d+)',
                r'/(\d+)/?$',
            ]

            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    try:
                        return int(match.group(1))
                    except ValueError:
                        continue

        return None

    def _extract_chapter_title(self, soup: BeautifulSoup) -> str:
        """Extract chapter title from soup."""
        selector = self.config.get("selectors", {}).get("chapter_title")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return "Untitled Chapter"

    def _extract_chapter_content(self, soup: BeautifulSoup) -> str:
        """Extract chapter content from soup."""
        selector = self.config.get("selectors", {}).get("chapter_content")
        if not selector:
            return ""

        content_element = soup.select_one(selector)
        if not content_element:
            return ""

        # Remove unwanted elements
        remove_selectors = self.config.get("content_processing", {}).get("remove_selectors", [])
        for remove_selector in remove_selectors:
            for element in content_element.select(remove_selector):
                element.decompose()

        # Extract text content
        paragraphs = []
        for p in content_element.find_all(['p', 'div'], recursive=True):
            text = p.get_text(strip=True)
            if text and text not in paragraphs:  # Avoid duplicates
                paragraphs.append(text)

        content = '\n\n'.join(paragraphs)

        # Apply content transformations
        content = self._apply_content_transformations(content)

        return content

    def _apply_content_transformations(self, content: str) -> str:
        """Apply content transformations based on configuration."""
        transformations = self.config.get("content_processing", {}).get("transformations", [])

        for transformation in transformations:
            transform_type = transformation.get("type")

            if transform_type == "remove_empty_paragraphs":
                content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
            elif transform_type == "normalize_whitespace":
                content = re.sub(r'\s+', ' ', content)
                content = re.sub(r'\n\s+', '\n', content)
            elif transform_type == "fix_encoding":
                # Fix common encoding issues
                content = content.replace(''', "'").replace('"', '"').replace('"', '"')

        return content.strip()
```

### Step 4: Create Module Init File

Create `src/wn_dl/providers/[provider_name]/__init__.py` :

```python
"""
[ProviderName] provider module.
"""

from .scraper import ProviderNameScraper

__all__ = ["ProviderNameScraper"]
```

### Step 5: Register Provider

Update `src/wn_dl/providers/__init__.py` :

```python
"""
Provider system for web novel scrapers.

This module manages the registration and discovery of provider-specific scrapers.
"""

from .registry import ProviderRegistry, register_provider, get_scraper_for_url, list_providers, list_supported_domains
from .novelbin import NovelBinScraper
from .providername import ProviderNameScraper  # Add your provider

# Create global registry instance
registry = ProviderRegistry()

# Register built-in providers
register_provider("novelbin", NovelBinScraper, ["novelbin.com"])
register_provider("providername", ProviderNameScraper, ["example.com"])  # Add your provider

__all__ = [
    "ProviderRegistry",
    "registry",
    "register_provider",
    "get_scraper_for_url",
    "list_providers",
    "list_supported_domains",
    "NovelBinScraper",
    "ProviderNameScraper",  # Add your provider
]
```

## HTML Analysis Guidelines

### 1. Novel Page Analysis

When analyzing a novel's main page, look for these key elements:

#### Required Elements

* **Title**: Usually in `<h1>`,  `<h2>`, or `.title` class
* **Author**: Often in `.author`,  `.writer`, or link with `/author/` in href
* **Description**: Typically in `.description`,  `.summary`, or `.synopsis`
* **Cover Image**: Look for `<img>` with `.cover`,  `.poster`, or in meta tags

#### Optional Elements

* **Genres**: Usually links with `/genre/` in href or `.genre` class
* **Tags**: Similar to genres, often `.tag` or `.keyword`
* **Status**: Text containing "ongoing", "completed", "hiatus"
* **Rating**: Numbers with `.rating`,  `.score`, or star elements
* **Chapter Count**: Often displayed as "123 chapters"

#### Example Analysis Process

```html
<!-- 1. Identify the main container -->
<div class="novel-info">
    <!-- 2. Find title element -->
    <h1 class="novel-title">The Great Adventure</h1>

    <!-- 3. Find author -->
    <div class="author-info">
        <span>Author: </span>
        <a href="/author/john-doe">John Doe</a>
    </div>

    <!-- 4. Find description -->
    <div class="novel-description">
        <p>This is an epic tale of...</p>
    </div>

    <!-- 5. Find metadata -->
    <div class="novel-meta">
        <span class="status">Status: Ongoing</span>
        <span class="rating">Rating: 4.5/5</span>
    </div>
</div>
```

### 2. Chapter Discovery Analysis

#### Static Chapter Lists

```html
<!-- Simple list structure -->
<div class="chapter-list">
    <ul>
        <li><a href="/chapter-1">Chapter 1: Beginning</a></li>
        <li><a href="/chapter-2">Chapter 2: Journey</a></li>
    </ul>
</div>

<!-- Table structure -->
<table class="chapters">
    <tr>
        <td><a href="/ch/1">Chapter 1</a></td>
        <td>2023-01-01</td>
    </tr>
</table>
```

#### AJAX-Loaded Chapters

```html
<!-- Container that gets populated via AJAX -->
<div id="chapter-container" data-novel-id="12345">
    <!-- Chapters loaded dynamically -->
</div>

<!-- Trigger button/tab -->
<button onclick="loadChapters()" data-target="#chapter-container">
    Load Chapters
</button>
```

#### Paginated Chapters

```html
<!-- Chapters split across multiple pages -->
<div class="chapter-list">
    <!-- Current page chapters -->
</div>

<div class="pagination">
    <a href="?page=1">1</a>
    <a href="?page=2" class="current">2</a>
    <a href="?page=3">3</a>
    <a href="?page=4" class="next">Next</a>
</div>
```

### 3. Chapter Content Analysis

#### Content Container Identification

```html
<!-- Main content wrapper -->
<div class="chapter-wrapper">
    <!-- Chapter title -->
    <h1 class="chapter-title">Chapter 1: The Beginning</h1>

    <!-- Chapter content -->
    <div class="chapter-content">
        <p>First paragraph of content...</p>
        <p>Second paragraph...</p>

        <!-- Possible interruptions to remove -->
        <div class="ads">Advertisement</div>
        <div class="author-note">Author's note...</div>

        <p>More content...</p>
    </div>

    <!-- Navigation elements to ignore -->
    <div class="chapter-nav">
        <a href="/prev">Previous</a>
        <a href="/next">Next</a>
    </div>
</div>
```

#### Content Extraction Strategy

1. **Find main content container**: Usually `.content`, `.chapter-content`, `#content`
2. **Identify content elements**: Typically `<p>` tags, sometimes `<div>`
3. **Remove unwanted elements**: Ads, navigation, comments, author notes
4. **Extract clean text**: Get text content while preserving paragraph structure

## Configuration Patterns

### Selector Patterns

#### CSS Selector Best Practices

```yaml
selectors:
  # Use specific selectors to avoid false matches
  title: "h1.novel-title"  # Better than just "h1"

  # Use attribute selectors for reliability
  author: "a[href*='/author/']"  # Links containing '/author/'

  # Use multiple fallback selectors
  description: ".description, .summary, .synopsis"

  # Use descendant selectors for precision
  rating: ".rating-section .score"

  # Use pseudo-selectors for specific elements
  genres: ".genre-list a:not(.disabled)"
```

#### Common Selector Patterns

```yaml
# Title patterns
title: "h1.title, h1.novel-title, .book-title h1"

# Author patterns
author: ".author a, .writer-name, a[href*='/author/']"

# Description patterns
description: ".description, .summary, .synopsis, .book-desc"

# Cover image patterns
cover_image: ".cover img, .poster img, meta[property='og:image']"

# Chapter list patterns
chapter_list: ".chapter-list a, .chapters a, ul.chapters li a"

# Chapter content patterns
chapter_content: ".chapter-content, .content, #chapter-body"
```

### Rate Limiting Configuration

```yaml
rate_limiting:
  # Basic rate limiting
  requests_per_minute: 30        # Max 30 requests per minute
  burst_limit: 5                 # Allow 5 rapid requests

  # Backoff strategy
  backoff_factor: 2.0           # Exponential backoff multiplier
  max_backoff: 60.0             # Maximum backoff time in seconds

  # Adaptive rate limiting
  adaptive: true                # Adjust based on response times
  target_response_time: 2.0     # Target response time in seconds
```

### Error Handling Configuration

```yaml
error_handling:
  # Retry configuration
  max_retries: 3                # Maximum retry attempts
  retry_delay: 5.0              # Base delay between retries
  retry_backoff: 2.0            # Backoff multiplier

  # Failure handling
  max_consecutive_failures: 5   # Stop after 5 consecutive failures
  skip_on_error: false          # Don't skip chapters on error

  # Timeout configuration
  request_timeout: 30           # Request timeout in seconds
  total_timeout: 300            # Total operation timeout
```

## Testing and Validation

### 1. Unit Testing

Create test files for your provider:

```python
# tests/unit/providers/test_providername.py
import pytest
from unittest.mock import Mock, patch
from bs4 import BeautifulSoup

from wn_dl.providers.providername import ProviderNameScraper
from wn_dl.core.models import NovelMetadata, ChapterData

class TestProviderNameScraper:
    @pytest.fixture
    def scraper(self):
        config = {
            "provider": {"base_url": "https://example.com"},
            "selectors": {
                "title": "h1.title",
                "author": ".author",
                "description": ".description"
            }
        }
        return ProviderNameScraper(config)

    def test_extract_title(self, scraper):
        html = '<h1 class="title">Test Novel</h1>'
        soup = BeautifulSoup(html, 'html.parser')
        title = scraper._extract_title(soup)
        assert title == "Test Novel"

    def test_extract_author(self, scraper):
        html = '<div class="author">John Doe</div>'
        soup = BeautifulSoup(html, 'html.parser')
        author = scraper._extract_author(soup)
        assert author == "John Doe"
```

### 2. Integration Testing

Test with real URLs (use sparingly):

```python
# tests/integration/test_providername_integration.py
import pytest
import asyncio

from wn_dl.providers.providername import ProviderNameScraper
from wn_dl.config import get_provider_config

@pytest.mark.integration
class TestProviderNameIntegration:
    @pytest.fixture
    def scraper(self):
        config = get_provider_config("providername")
        return ProviderNameScraper(config)

    @pytest.mark.asyncio
    async def test_get_novel_metadata(self, scraper):
        # Use a known stable novel URL for testing
        test_url = "https://example.com/novel/test-novel"
        metadata = await scraper.get_novel_metadata(test_url)

        assert metadata is not None
        assert metadata.title
        assert metadata.author
        assert metadata.source_url == test_url
```

### 3. Manual Testing Checklist

* [ ] Novel metadata extraction works correctly
* [ ] Chapter list discovery finds all chapters
* [ ] Chapter content extraction is clean and complete
* [ ] Rate limiting respects configured limits
* [ ] Error handling works for various failure scenarios
* [ ] URLs are properly validated
* [ ] Content transformations work as expected

## Best Practices

### 1. Code Organization

* **Separate concerns**: Keep extraction logic separate from HTTP handling
* **Use helper methods**: Break down complex extraction into smaller methods
* **Follow naming conventions**: Use descriptive method names like `_extract_title`
* **Add comprehensive logging**: Log important steps and errors
* **Handle edge cases**: Account for missing elements and malformed HTML

### 2. Configuration Management

* **Use descriptive selectors**: Comment complex CSS selectors
* **Provide fallbacks**: Include alternative selectors for robustness
* **Document patterns**: Explain URL patterns and ID extraction logic
* **Version configurations**: Track changes to selectors over time

### 3. Error Handling

* **Graceful degradation**: Continue processing even if some data is missing
* **Detailed error messages**: Include context about what failed
* **Retry logic**: Implement exponential backoff for transient failures
* **Validation**: Validate extracted data before returning

### 4. Performance Optimization

* **Efficient selectors**: Use specific selectors to minimize DOM traversal
* **Batch operations**: Group related extractions together
* **Cache responses**: Avoid redundant requests where possible
* **Async operations**: Use async/await for concurrent processing

### 5. Maintenance

* **Monitor for changes**: Website structures change over time
* **Update selectors**: Keep selectors current with site updates
* **Test regularly**: Run integration tests to catch breaking changes
* **Document assumptions**: Note any site-specific behavior or quirks

## Common Patterns and Solutions

### 1. Dynamic Content Loading

Many sites load content dynamically. Handle this with:

```python
async def _wait_for_content(self, soup: BeautifulSoup, selector: str, timeout: int = 10):
    """Wait for dynamic content to load."""
    import time
    start_time = time.time()

    while time.time() - start_time < timeout:
        element = soup.select_one(selector)
        if element and element.get_text(strip=True):
            return element
        await asyncio.sleep(0.5)
        # Re-fetch the page
        soup = await self._get_soup(soup.base_url)

    return None
```

### 2. Anti-Bot Protection

Handle CloudFlare and similar protections:

```python
def _create_session(self):
    """Create session with anti-bot protection handling."""
    import cloudscraper
    return cloudscraper.create_scraper(
        browser={
            'browser': 'chrome',
            'platform': 'windows',
            'mobile': False
        }
    )
```

### 3. Chapter Number Extraction

Robust chapter number extraction:

```python
def _extract_chapter_number(self, title: str, url: str) -> Optional[int]:
    """Extract chapter number with multiple fallback strategies."""
    # Strategy 1: From title
    if title:
        patterns = [
            r'chapter\s*(\d+)',
            r'ch\.?\s*(\d+)',
            r'^(\d+)\s*[-:]',
            r'第(\d+)章',  # Chinese
            r'(\d+)話',    # Japanese
        ]
        for pattern in patterns:
            match = re.search(pattern, title, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    continue

    # Strategy 2: From URL
    if url:
        patterns = [
            r'/chapter-(\d+)',
            r'/ch-(\d+)',
            r'/c(\d+)',
            r'/(\d+)/?$',
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    continue

    return None
```

This comprehensive guide provides all the necessary patterns and conventions for implementing new providers in the wn-dl application. Follow these guidelines to ensure consistent, maintainable, and robust provider implementations.

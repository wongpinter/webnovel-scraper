# Provider Implementation Template

This template provides a quick-start guide for implementing a new provider. Copy and customize the files below.

## Quick Start Checklist

- [ ] Analyze target website HTML structure
- [ ] Create configuration file
- [ ] Implement scraper class
- [ ] Create module init file
- [ ] Register provider
- [ ] Write tests
- [ ] Test with real URLs

## 1. Configuration Template

**File**: `config/[provider_name]-provider.yaml`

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
  
  # Chapter discovery selectors
  chapter_list: ".chapter-list a"
  
  # Chapter content selectors
  chapter_title: ".chapter-title"
  chapter_content: ".chapter-content"

# Chapter discovery settings
chapter_discovery:
  discovery_method: "static"  # Options: static, ajax, pagination

# Content processing settings
content_processing:
  remove_selectors:
    - ".ads"
    - ".navigation"
    - ".comments"
  
  transformations:
    - type: "remove_empty_paragraphs"
    - type: "normalize_whitespace"

# Rate limiting
rate_limiting:
  requests_per_minute: 30
  burst_limit: 5

# Error handling
error_handling:
  max_consecutive_failures: 5
  retry_delay: 5.0

# Output formatting
output:
  chapter_title_format: "title_only"
```

## 2. Scraper Template

**File**: `src/wn_dl/providers/[provider_name]/scraper.py`

```python
"""
[ProviderName] scraper implementation.
"""

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ...core.base_scraper import BaseNovelScraper
from ...core.models import ChapterData, NovelMetadata, NovelStatus

logger = logging.getLogger(__name__)


class ProviderNameScraper(BaseNovelScraper):
    """Scraper implementation for [ProviderName]."""

    def get_provider_name(self) -> str:
        return "ProviderName"

    async def get_novel_metadata(self, novel_url: str) -> Optional[NovelMetadata]:
        """Extract novel metadata."""
        if not self._validate_url(novel_url):
            logger.error(f"Invalid URL: {novel_url}")
            return None

        soup = await self._get_soup(novel_url)
        if soup is None:
            return None

        try:
            metadata = NovelMetadata(
                title=self._extract_title(soup),
                author=self._extract_author(soup),
                description=self._extract_description(soup),
                source_url=novel_url,
                cover_url=self._extract_cover_url(soup, novel_url),
                genres=self._extract_genres(soup),
                tags=self._extract_tags(soup),
                status=self._extract_status(soup),
                rating=self._extract_rating(soup),
                provider=self.get_provider_name()
            )
            
            logger.info(f"Extracted metadata for: {metadata.title}")
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
            return None

    async def get_chapter_list(self, novel_url: str) -> List[Dict[str, str]]:
        """Get list of all chapters."""
        return await self._get_chapters_static(novel_url)

    async def scrape_chapter_content(self, chapter_url: str) -> Optional[ChapterData]:
        """Extract chapter content."""
        soup = await self._get_soup(chapter_url)
        if soup is None:
            return None
        
        try:
            title = self._extract_chapter_title(soup)
            content = self._extract_chapter_content(soup)
            
            if not content:
                logger.error(f"No content found: {chapter_url}")
                return None
            
            chapter_data = ChapterData(
                title=title or "Untitled Chapter",
                content=content,
                url=chapter_url,
                chapter_number=self._extract_chapter_number(title, chapter_url),
                is_cleaned=True,
            )
            
            chapter_data.calculate_word_count()
            return chapter_data
            
        except Exception as e:
            logger.error(f"Error extracting chapter: {e}")
            return None

    # Helper methods
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract novel title."""
        selector = self.config.get("selectors", {}).get("title")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return "Unknown Title"

    def _extract_author(self, soup: BeautifulSoup) -> str:
        """Extract author name."""
        selector = self.config.get("selectors", {}).get("author")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return "Unknown Author"

    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract description."""
        selector = self.config.get("selectors", {}).get("description")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return ""

    def _extract_cover_url(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        """Extract cover image URL."""
        selector = self.config.get("selectors", {}).get("cover_image")
        if selector:
            element = soup.select_one(selector)
            if element:
                cover_url = element.get('src') or element.get('content')
                if cover_url:
                    return urljoin(base_url, cover_url)
        return None

    def _extract_genres(self, soup: BeautifulSoup) -> List[str]:
        """Extract genres."""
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
        """Extract novel status."""
        selector = self.config.get("selectors", {}).get("status")
        if selector:
            element = soup.select_one(selector)
            if element:
                status_text = element.get_text(strip=True).lower()
                if "completed" in status_text:
                    return NovelStatus.COMPLETED
                elif "ongoing" in status_text:
                    return NovelStatus.ONGOING
                elif "hiatus" in status_text:
                    return NovelStatus.HIATUS
        return NovelStatus.UNKNOWN

    async def _get_chapters_static(self, novel_url: str) -> List[Dict[str, str]]:
        """Get chapters from static page."""
        soup = await self._get_soup(novel_url)
        if soup is None:
            return []

        chapters = []
        selector = self.config.get("selectors", {}).get("chapter_list")
        
        if selector:
            chapter_links = soup.select(selector)
            for i, link in enumerate(chapter_links):
                chapter_url = link.get('href')
                chapter_title = link.get_text(strip=True)

                if chapter_url:
                    if not chapter_url.startswith('http'):
                        chapter_url = urljoin(self.base_url, chapter_url)

                    chapters.append({
                        'title': chapter_title,
                        'url': chapter_url,
                        'number': self._extract_chapter_number(chapter_title, chapter_url) or (i + 1),
                    })

        return chapters

    def _extract_chapter_number(self, title: str, url: str) -> Optional[int]:
        """Extract chapter number."""
        if title:
            patterns = [r'chapter\s*(\d+)', r'ch\.?\s*(\d+)', r'^(\d+)\s*[-:]']
            for pattern in patterns:
                match = re.search(pattern, title, re.IGNORECASE)
                if match:
                    try:
                        return int(match.group(1))
                    except ValueError:
                        continue
        
        if url:
            patterns = [r'/chapter-(\d+)', r'/ch-(\d+)', r'/(\d+)/?$']
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    try:
                        return int(match.group(1))
                    except ValueError:
                        continue
        
        return None

    def _extract_chapter_title(self, soup: BeautifulSoup) -> str:
        """Extract chapter title."""
        selector = self.config.get("selectors", {}).get("chapter_title")
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        return "Untitled Chapter"

    def _extract_chapter_content(self, soup: BeautifulSoup) -> str:
        """Extract chapter content."""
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

        # Extract paragraphs
        paragraphs = []
        for p in content_element.find_all(['p', 'div'], recursive=True):
            text = p.get_text(strip=True)
            if text and text not in paragraphs:
                paragraphs.append(text)

        return '\n\n'.join(paragraphs)
```

## 3. Module Init Template

**File**: `src/wn_dl/providers/[provider_name]/__init__.py`

```python
"""
[ProviderName] provider module.
"""

from .scraper import ProviderNameScraper

__all__ = ["ProviderNameScraper"]
```

## 4. Registration Template

**Update**: `src/wn_dl/providers/__init__.py`

```python
# Add import
from .providername import ProviderNameScraper

# Add registration
register_provider("providername", ProviderNameScraper, ["example.com"])

# Add to __all__
__all__ = [
    # ... existing exports
    "ProviderNameScraper",
]
```

## 5. Test Template

**File**: `tests/unit/providers/test_[provider_name].py`

```python
import pytest
from bs4 import BeautifulSoup

from wn_dl.providers.providername import ProviderNameScraper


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

## HTML Analysis Workflow

1. **Open target website** in browser
2. **Inspect novel page** - Right-click → Inspect Element
3. **Find key elements**:
   - Title: Look for `<h1>`, `<h2>`, or `.title` class
   - Author: Often `.author` or links with `/author/` in href
   - Description: Usually `.description`, `.summary`, `.synopsis`
   - Cover: `<img>` with `.cover` or in meta tags
4. **Find chapter list**:
   - Static: Look for `.chapter-list`, `.chapters` with `<a>` tags
   - AJAX: Check Network tab for XHR requests when loading chapters
5. **Inspect chapter page**:
   - Title: `.chapter-title`, `.chapter-name`
   - Content: `.chapter-content`, `.content`, `#content`
6. **Test selectors** in browser console:
   ```javascript
   document.querySelector('h1.title').textContent
   document.querySelectorAll('.chapter-list a').length
   ```

## Common Selector Patterns

```yaml
# Titles
title: "h1.title, h1.novel-title, .book-title h1"

# Authors
author: ".author a, .writer-name, a[href*='/author/']"

# Descriptions
description: ".description, .summary, .synopsis"

# Cover images
cover_image: ".cover img, .poster img, meta[property='og:image']"

# Chapter lists
chapter_list: ".chapter-list a, .chapters a, ul.chapters li a"

# Chapter content
chapter_content: ".chapter-content, .content, #chapter-body"
```

## Testing Commands

```bash
# Run unit tests
python -m pytest tests/unit/providers/test_providername.py -v

# Run integration tests
python -m pytest tests/integration/test_providername_integration.py -v

# Test with real URL
python examples/test_providername.py
```

This template provides everything needed to quickly implement a new provider. Customize the selectors and logic based on your target website's structure.

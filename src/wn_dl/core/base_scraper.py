"""
Abstract base scraper class defining the interface for web novel scrapers.

This module provides the base class that all provider-specific scrapers must inherit from.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import aiohttp
import cloudscraper
from bs4 import BeautifulSoup

from .models import ChapterData, NovelMetadata
from .retry_handler import RetryHandler

logger = logging.getLogger(__name__)


class HTTPError(Exception):
    """Custom HTTP error with status code."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


def parse_retry_after_header(retry_after_value: str) -> Optional[float]:
    """
    Parse Retry-After header value and return delay in seconds.

    Supports both numeric (seconds) and HTTP-date formats as per RFC 7231.

    Args:
        retry_after_value: Value from Retry-After header

    Returns:
        Delay in seconds, or None if parsing fails
    """
    if not retry_after_value:
        return None

    retry_after_value = retry_after_value.strip()

    # Try parsing as numeric value (seconds)
    try:
        delay = float(retry_after_value)
        # Ensure reasonable bounds (max 5 minutes)
        return min(max(delay, 1.0), 300.0)
    except ValueError:
        pass

    # Try parsing as HTTP-date format
    try:
        retry_time = parsedate_to_datetime(retry_after_value)
        current_time = datetime.now(retry_time.tzinfo)
        delay = (retry_time - current_time).total_seconds()
        # Ensure reasonable bounds (max 5 minutes, min 1 second)
        return min(max(delay, 1.0), 300.0)
    except (ValueError, TypeError, OverflowError):
        pass

    logger.warning(f"Failed to parse Retry-After header value: {retry_after_value}")
    return None


class BaseNovelScraper(ABC):
    """
    Abstract base class for web novel scrapers.

    This class defines the interface that all provider-specific scrapers must implement.
    It provides common functionality for HTTP requests, rate limiting, and error handling.
    """

    def __init__(
        self, config: Dict[str, Any], session: Optional[aiohttp.ClientSession] = None
    ):
        """
        Initialize the scraper with configuration.

        Args:
            config: Provider-specific configuration dictionary
            session: Optional aiohttp session (will create one if not provided)
        """
        self.config = config
        self.session = session
        self.cloudscraper_session = None
        self.base_url = config.get("provider", {}).get("base_url", "")
        self.rate_limit = config.get("request", {}).get("rate_limit", 0.5)
        self.max_retries = config.get("request", {}).get("max_retries", 3)
        self.timeout = config.get("request", {}).get("timeout", 30)
        self.user_agent = config.get("request", {}).get(
            "user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

        # Rate limiting
        self._last_request_time = 0.0

        # Initialize advanced retry handler with configuration
        self.retry_handler = self._create_retry_handler()

        logger.info(
            f"Initialized {self.__class__.__name__} with base_url: {self.base_url}"
        )

    def _create_retry_handler(self) -> RetryHandler:
        """
        Create retry handler with configuration from provider config.

        Returns:
            Configured RetryHandler instance
        """
        from .retry_handler import CircuitBreakerConfig, RateLimitConfig, RetryConfig

        # Get retry configuration from provider config
        error_handling = self.config.get("error_handling", {})
        request_config = self.config.get("request", {})

        # Configure retry behavior with provider-specific delays
        retry_delays = error_handling.get("retry_delays", [1, 2, 4, 8])
        retry_config = RetryConfig(
            max_retries=request_config.get("max_retries", 3),
            base_delay=retry_delays[0] if retry_delays else 1.0,
            max_delay=retry_delays[-1] if retry_delays else 30.0,
            backoff_factor=2.0,
            jitter=True,
            retry_on_status_codes=error_handling.get(
                "retry_on_status", [429, 500, 502, 503, 504]
            ),
        )

        # Configure circuit breaker with provider-specific settings
        circuit_breaker_config = error_handling.get("circuit_breaker", {})
        circuit_config = CircuitBreakerConfig(
            failure_threshold=circuit_breaker_config.get("failure_threshold", 5),
            recovery_timeout=circuit_breaker_config.get("recovery_timeout", 60.0),
        )

        # Configure adaptive rate limiting with provider-specific settings
        rate_limiting_config = error_handling.get("rate_limiting", {})
        rate_limit_config = RateLimitConfig(
            requests_per_second=rate_limiting_config.get(
                "requests_per_second", 1.0 / request_config.get("rate_limit", 0.5)
            ),
            burst_size=rate_limiting_config.get("burst_size", 3),
            adaptive=rate_limiting_config.get("adaptive", True),
        )

        return RetryHandler(retry_config, circuit_config, rate_limit_config)

    async def __aenter__(self):
        """Async context manager entry."""
        if self.session is None:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            headers = {"User-Agent": self.user_agent}
            headers.update(self.config.get("request", {}).get("headers", {}))

            self.session = aiohttp.ClientSession(timeout=timeout, headers=headers)

        # Initialize cloudscraper session
        if self.cloudscraper_session is None:
            self.cloudscraper_session = cloudscraper.create_scraper()
            self.cloudscraper_session.headers.update({"User-Agent": self.user_agent})
            self.cloudscraper_session.headers.update(
                self.config.get("request", {}).get("headers", {})
            )

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
        if self.cloudscraper_session:
            self.cloudscraper_session.close()

    async def _rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        import time

        current_time = time.time()
        time_since_last = current_time - self._last_request_time

        if time_since_last < self.rate_limit:
            sleep_time = self.rate_limit - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            await asyncio.sleep(sleep_time)

        self._last_request_time = time.time()

    async def _make_request_raw(self, url: str, **kwargs) -> aiohttp.ClientResponse:
        """
        Make a single HTTP request without retry logic.

        Args:
            url: URL to request
            **kwargs: Additional arguments for aiohttp request

        Returns:
            Response object

        Raises:
            HTTPError: If request fails with non-success status
            Exception: For other request errors
        """
        logger.debug(f"Making request to {url}")

        async with self.session.get(url, **kwargs) as response:
            if response.status == 200:
                return response
            elif response.status in [429, 500, 502, 503, 504]:
                # Check for Retry-After header on 429 responses
                if response.status == 429:
                    retry_after = response.headers.get("Retry-After")
                    if retry_after:
                        wait_time = parse_retry_after_header(retry_after)
                        if wait_time:
                            # Create custom exception with retry delay info
                            error = HTTPError(
                                response.status,
                                f"Rate limited, retry after {wait_time}s",
                            )
                            error.retry_after = wait_time
                            raise error

                raise HTTPError(response.status, f"HTTP {response.status}")
            else:
                raise HTTPError(response.status, f"HTTP {response.status}")

    async def _make_request(
        self, url: str, **kwargs
    ) -> Optional[aiohttp.ClientResponse]:
        """
        Make an HTTP request with advanced retry logic.

        Args:
            url: URL to request
            **kwargs: Additional arguments for aiohttp request

        Returns:
            Response object or None if all retries failed
        """
        await self._rate_limit()

        try:
            return await self.retry_handler.execute(
                self._make_request_raw, url, **kwargs
            )
        except Exception as e:
            logger.error(f"All retry attempts failed for {url}: {e}")
            return None

    async def _get_soup_raw(self, url: str) -> BeautifulSoup:
        """
        Make a single request using cloudscraper without retry logic.

        Args:
            url: URL to scrape

        Returns:
            BeautifulSoup object

        Raises:
            HTTPError: If request fails with non-success status
            Exception: For other request errors
        """
        logger.debug(f"Making request to {url}")

        # Initialize cloudscraper session if not already done
        if self.cloudscraper_session is None:
            self.cloudscraper_session = cloudscraper.create_scraper()
            self.cloudscraper_session.headers.update({"User-Agent": self.user_agent})
            self.cloudscraper_session.headers.update(
                self.config.get("request", {}).get("headers", {})
            )

        # Use cloudscraper for Cloudflare bypass
        response = self.cloudscraper_session.get(url, timeout=self.timeout)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "lxml")
            return soup
        elif response.status_code in [429, 500, 502, 503, 504]:
            # Check for Retry-After header on 429 responses
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                if retry_after:
                    wait_time = parse_retry_after_header(retry_after)
                    if wait_time:
                        # Create custom exception with retry delay info
                        error = HTTPError(
                            response.status_code,
                            f"Rate limited, retry after {wait_time}s",
                        )
                        error.retry_after = wait_time
                        raise error

            raise HTTPError(response.status_code, f"HTTP {response.status_code}")
        else:
            raise HTTPError(response.status_code, f"HTTP {response.status_code}")

    async def _get_soup(self, url: str) -> Optional[BeautifulSoup]:
        """
        Get BeautifulSoup object from URL using cloudscraper with advanced retry logic.

        Args:
            url: URL to scrape

        Returns:
            BeautifulSoup object or None if request failed
        """
        await self._rate_limit()

        try:
            return await self.retry_handler.execute(self._get_soup_raw, url)
        except Exception as e:
            logger.error(f"All retry attempts failed for {url}: {e}")
            return None

    def _extract_text_by_selector(
        self, soup: BeautifulSoup, selector: str, attribute: Optional[str] = None
    ) -> Optional[str]:
        """
        Extract text using CSS selector.

        Args:
            soup: BeautifulSoup object
            selector: CSS selector
            attribute: Optional attribute to extract instead of text

        Returns:
            Extracted text or None if not found
        """
        try:
            element = soup.select_one(selector)
            if element:
                if attribute:
                    return element.get(attribute)
                else:
                    return element.get_text(strip=True)
        except Exception as e:
            logger.debug(f"Failed to extract with selector '{selector}': {e}")

        return None

    def _extract_list_by_selector(
        self, soup: BeautifulSoup, selector: str, attribute: Optional[str] = None
    ) -> List[str]:
        """
        Extract list of texts using CSS selector.

        Args:
            soup: BeautifulSoup object
            selector: CSS selector
            attribute: Optional attribute to extract instead of text

        Returns:
            List of extracted texts
        """
        try:
            elements = soup.select(selector)
            if attribute:
                return [elem.get(attribute) for elem in elements if elem.get(attribute)]
            else:
                return [
                    elem.get_text(strip=True)
                    for elem in elements
                    if elem.get_text(strip=True)
                ]
        except Exception as e:
            logger.debug(f"Failed to extract list with selector '{selector}': {e}")
            return []

    def _clean_content(self, soup: BeautifulSoup) -> str:
        """
        Clean chapter content by removing ads and unwanted elements while preserving paragraph structure.

        Args:
            soup: BeautifulSoup object containing chapter content

        Returns:
            Cleaned text content with proper paragraph breaks
        """
        # Remove unwanted elements based on configuration
        remove_selectors = self.config.get("content_cleaning", {}).get(
            "remove_selectors", []
        )
        for selector in remove_selectors:
            try:
                for element in soup.select(selector):
                    element.decompose()
            except Exception as e:
                logger.debug(
                    f"Failed to remove elements with selector '{selector}': {e}"
                )

        # Extract text while preserving paragraph structure
        text = self._extract_paragraphs(soup)

        # Apply text processing
        text_processing = self.config.get("content_cleaning", {}).get(
            "text_processing", {}
        )

        if text_processing.get("remove_empty_lines", True):
            # Remove empty lines but preserve paragraph breaks (double newlines)
            import re

            # First, protect double newlines by replacing them with a placeholder
            text = re.sub(r"\n\n", "<<<PARAGRAPH_BREAK>>>", text)
            # Remove empty lines
            lines = [line.strip() for line in text.split("\n") if line.strip()]
            text = "\n".join(lines)
            # Restore paragraph breaks
            text = text.replace("<<<PARAGRAPH_BREAK>>>", "\n\n")

        if text_processing.get("normalize_whitespace", True):
            import re

            # Normalize whitespace within paragraphs but preserve paragraph breaks
            text = re.sub(r"[ \t]+", " ", text)  # Multiple spaces/tabs to single space
            text = re.sub(
                r"\n{3,}", "\n\n", text
            )  # Multiple newlines to double newline

        return text

    def _extract_paragraphs(self, soup: BeautifulSoup) -> str:
        """
        Extract text content while preserving paragraph structure.

        Args:
            soup: BeautifulSoup object containing content

        Returns:
            Text with proper paragraph breaks
        """
        import re

        # Block-level elements that should create paragraph breaks
        block_elements = {
            "p",
            "div",
            "br",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "blockquote",
            "pre",
            "ul",
            "ol",
            "li",
            "section",
            "article",
        }

        paragraphs = []

        # First, try to extract paragraphs from <p> tags specifically
        p_tags = soup.find_all("p")
        if p_tags:
            for p in p_tags:
                text = p.get_text(strip=True)
                if text:
                    paragraphs.append(text)

        # If no <p> tags found or very few, fall back to div-based extraction
        if len(paragraphs) < 2:
            paragraphs = []

            # Look for content in div elements
            content_divs = soup.find_all(["div", "section", "article"])
            for div in content_divs:
                # Skip if this div contains other block elements (likely a container)
                if div.find(["div", "section", "article", "p"]):
                    continue

                text = div.get_text(strip=True)
                if text and len(text) > 20:  # Only consider substantial text blocks
                    paragraphs.append(text)

        # If still no good paragraphs, try line-by-line approach
        if len(paragraphs) < 2:
            paragraphs = []

            # Get all text and split by common paragraph indicators
            all_text = soup.get_text()

            # Split by double newlines, periods followed by newlines, or other indicators
            potential_paragraphs = re.split(
                r"\n\s*\n|\.\s*\n|(?<=[.!?])\s*\n(?=[A-Z])", all_text
            )

            for para in potential_paragraphs:
                text = para.strip()
                if text and len(text) > 20:  # Only substantial paragraphs
                    # Clean up whitespace within the paragraph
                    text = re.sub(r"\s+", " ", text)
                    paragraphs.append(text)

        # Join paragraphs with double newlines
        result = "\n\n".join(paragraphs) if paragraphs else soup.get_text(strip=True)

        # Final cleanup
        result = re.sub(r"\n{3,}", "\n\n", result)  # No more than double newlines
        result = result.strip()

        return result

    def _validate_url(self, url: str) -> bool:
        """
        Validate if URL belongs to this provider.

        Args:
            url: URL to validate

        Returns:
            True if URL is valid for this provider
        """
        try:
            parsed = urlparse(url)
            base_parsed = urlparse(self.base_url)
            return parsed.netloc == base_parsed.netloc
        except Exception:
            return False

    # Abstract methods that must be implemented by subclasses

    @abstractmethod
    async def get_novel_metadata(self, novel_url: str) -> Optional[NovelMetadata]:
        """
        Extract novel metadata from the main novel page.

        Args:
            novel_url: URL of the novel's main page

        Returns:
            NovelMetadata object or None if extraction failed
        """
        pass

    @abstractmethod
    async def get_chapter_list(self, novel_url: str) -> List[Dict[str, str]]:
        """
        Get list of all available chapters.

        Args:
            novel_url: URL of the novel's main page

        Returns:
            List of dictionaries containing chapter info (title, url, number)
        """
        pass

    @abstractmethod
    async def scrape_chapter_content(self, chapter_url: str) -> Optional[ChapterData]:
        """
        Extract content from a single chapter.

        Args:
            chapter_url: URL of the chapter page

        Returns:
            ChapterData object or None if extraction failed
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """
        Get the name of this provider.

        Returns:
            Provider name string
        """
        pass

"""
Provider system for web novel scrapers.

This module manages the registration and discovery of provider-specific scrapers.
"""

from .novelbin import NovelBinScraper
from .registry import (
    ProviderRegistry,
    get_scraper_for_url,
    list_providers,
    list_supported_domains,
    register_provider,
    registry,
)

# Register built-in providers
register_provider("novelbin", NovelBinScraper, ["novelbin.com"])

__all__ = [
    "ProviderRegistry",
    "registry",
    "register_provider",
    "get_scraper_for_url",
    "list_providers",
    "list_supported_domains",
    "NovelBinScraper",
]

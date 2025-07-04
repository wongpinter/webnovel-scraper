# Provider Quick Start Guide

This guide provides a streamlined workflow for implementing new providers in the wn-dl application.

## 🚀 Quick Implementation Workflow

### Step 1: Analyze Target Website
```bash
# Use the HTML analysis tool to understand the site structure
python scripts/analyze_html_structure.py https://example.com/novel/test-novel https://example.com/chapter/1

# This will output suggested CSS selectors and configuration
```

### Step 2: Create Provider Files

1. **Copy template files**:
   ```bash
   # Copy configuration template
   cp docs/PROVIDER_TEMPLATE.md config/newprovider-provider.yaml
   
   # Create provider directory
   mkdir -p src/wn_dl/providers/newprovider
   ```

2. **Customize configuration** (`config/newprovider-provider.yaml`):
   - Update `provider.name` and `provider.base_url`
   - Replace selectors with ones from HTML analysis
   - Configure chapter discovery method
   - Set rate limiting and error handling

3. **Implement scraper** (`src/wn_dl/providers/newprovider/scraper.py`):
   - Copy template from `docs/PROVIDER_TEMPLATE.md`
   - Update class name and provider name
   - Customize extraction methods if needed

4. **Create module init** (`src/wn_dl/providers/newprovider/__init__.py`):
   ```python
   from .scraper import NewProviderScraper
   __all__ = ["NewProviderScraper"]
   ```

5. **Register provider** (update `src/wn_dl/providers/__init__.py`):
   ```python
   from .newprovider import NewProviderScraper
   register_provider("newprovider", NewProviderScraper, ["example.com"])
   ```

### Step 3: Test Implementation
```bash
# Validate the provider implementation
python scripts/validate_provider.py newprovider https://example.com/novel/test-novel https://example.com/chapter/1

# Run unit tests
python -m pytest tests/unit/providers/test_newprovider.py -v
```

### Step 4: Integration Testing
```bash
# Test with the main application
python -m wn_dl https://example.com/novel/test-novel --output ./test_output
```

## 📋 Implementation Checklist

### Configuration (`config/newprovider-provider.yaml`)
- [ ] Provider name and base URL set
- [ ] All required selectors defined:
  - [ ] `title` - Novel title selector
  - [ ] `author` - Author name selector  
  - [ ] `description` - Novel description selector
  - [ ] `chapter_list` - Chapter list selector
  - [ ] `chapter_title` - Chapter title selector
  - [ ] `chapter_content` - Chapter content selector
- [ ] Chapter discovery method configured
- [ ] Rate limiting settings appropriate
- [ ] Content processing rules defined

### Scraper Implementation (`src/wn_dl/providers/newprovider/scraper.py`)
- [ ] Class inherits from `BaseNovelScraper`
- [ ] `get_provider_name()` returns correct name
- [ ] `get_novel_metadata()` extracts all metadata
- [ ] `get_chapter_list()` discovers all chapters
- [ ] `scrape_chapter_content()` extracts clean content
- [ ] Helper methods handle edge cases
- [ ] Error handling is comprehensive
- [ ] Logging is appropriate

### Registration
- [ ] Provider imported in `__init__.py`
- [ ] Provider registered with correct domains
- [ ] Provider added to `__all__` exports

### Testing
- [ ] Unit tests written and passing
- [ ] Integration tests successful
- [ ] Manual testing with real URLs works
- [ ] Validation script passes (score > 60%)

## 🛠️ Common Implementation Patterns

### Novel Metadata Extraction
```python
def _extract_title(self, soup: BeautifulSoup) -> str:
    """Extract novel title with fallbacks."""
    selectors = [
        self.config.get("selectors", {}).get("title"),
        "h1.title", "h1.novel-title", ".book-title h1"
    ]
    
    for selector in selectors:
        if selector:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
    
    return "Unknown Title"
```

### Chapter Discovery
```python
async def get_chapter_list(self, novel_url: str) -> List[Dict[str, str]]:
    """Get chapters with multiple strategies."""
    discovery_method = self.config.get("chapter_discovery", {}).get("discovery_method", "static")
    
    if discovery_method == "ajax":
        return await self._get_chapters_ajax(novel_url)
    elif discovery_method == "pagination":
        return await self._get_chapters_pagination(novel_url)
    else:
        return await self._get_chapters_static(novel_url)
```

### Content Cleaning
```python
def _extract_chapter_content(self, soup: BeautifulSoup) -> str:
    """Extract and clean chapter content."""
    selector = self.config.get("selectors", {}).get("chapter_content")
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

## 🔧 Debugging Tips

### Common Issues and Solutions

1. **No chapters found**:
   - Check if chapters are loaded via AJAX
   - Verify chapter list selector
   - Check for pagination

2. **Empty chapter content**:
   - Verify content selector
   - Check if content is in nested elements
   - Review remove_selectors configuration

3. **Rate limiting issues**:
   - Increase delays in configuration
   - Implement exponential backoff
   - Check site's robots.txt

4. **Metadata extraction fails**:
   - Use browser dev tools to verify selectors
   - Check for dynamic content loading
   - Look for alternative selectors

### Debugging Commands
```bash
# Enable debug logging
export WN_DL_LOG_LEVEL=DEBUG

# Test specific components
python -c "
import asyncio
from wn_dl.providers.newprovider import NewProviderScraper
from wn_dl.config import get_provider_config

async def test():
    config = get_provider_config('newprovider')
    scraper = NewProviderScraper(config)
    metadata = await scraper.get_novel_metadata('https://example.com/novel/test')
    print(metadata)

asyncio.run(test())
"
```

## 📚 Reference Documentation

- **[Complete Implementation Guide](PROVIDER_IMPLEMENTATION_GUIDE.md)** - Comprehensive documentation
- **[Template Files](PROVIDER_TEMPLATE.md)** - Copy-paste templates
- **[HTML Analysis Tool](../scripts/analyze_html_structure.py)** - Automated selector discovery
- **[Validation Script](../scripts/validate_provider.py)** - Implementation testing

## 🎯 Success Criteria

A successful provider implementation should:

- ✅ **Extract complete metadata** (title, author, description, cover)
- ✅ **Discover all chapters** reliably
- ✅ **Extract clean content** without ads/navigation
- ✅ **Handle errors gracefully** with appropriate logging
- ✅ **Respect rate limits** to avoid being blocked
- ✅ **Pass validation** with score > 80%

## 🚀 Next Steps

After implementing a provider:

1. **Test thoroughly** with multiple novels
2. **Monitor for site changes** that break selectors
3. **Optimize performance** if needed
4. **Document any site-specific quirks**
5. **Consider contributing** back to the project

## 💡 Pro Tips

- **Start simple**: Get basic extraction working first, then add features
- **Use browser dev tools**: Essential for finding the right selectors
- **Test edge cases**: Empty descriptions, missing covers, etc.
- **Monitor logs**: They'll tell you what's failing
- **Be respectful**: Don't overwhelm sites with requests

Happy provider implementing! 🎉

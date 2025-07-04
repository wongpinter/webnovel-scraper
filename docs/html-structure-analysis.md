# NovelBin HTML Structure Analysis

## 1. Overview

This document analyzes the HTML structure of NovelBin (novelbin.com) to identify the CSS selectors and extraction patterns needed for the web novel scraper.

### 1.1 Site Information
- **Domain**: novelbin.com
- **Framework**: Bootstrap-based responsive design
- **Protection**: Cloudflare (handled by cloudscraper)
- **Content Type**: Web novels with chapter-based structure

### 1.2 Page Types Analyzed
1. **Novel Main Page**: Contains metadata, description, and chapter list
2. **Individual Chapter Page**: Contains chapter title and content

## 2. Novel Main Page Analysis

### 2.1 URL Pattern
```
https://novelbin.com/b/{novel-slug}
Example: https://novelbin.com/b/the-legendary-mechanic
```

### 2.2 Metadata Extraction

#### 2.2.1 Novel Title
```html
<h3 class="title" itemprop="name">The Legendary Mechanic</h3>
```
**CSS Selector**: `h3.title[itemprop='name']`
**Location**: Multiple locations, use the one in `.desc` section

#### 2.2.2 Author Information
```html
<a href="https://novelbin.com/a/Chocolion">Chocolion</a>
```
**CSS Selector**: `.info-meta a[href*='/a/']`
**Location**: Within `.info-meta` list items

#### 2.2.3 Cover Image
```html
<meta property="og:image" content="https://novelbin.com/media/novel/the-legendary-mechanic.jpg">
```
**CSS Selector**: `meta[property='og:image']`
**Attribute**: `content`
**Fallback**: `.book img` or `.lazy[data-src]`

#### 2.2.4 Description
```html
<div class="desc-text" itemprop="description">
    What do you do when you wake up and find yourself inside the very game that you love?
    <!-- Full description content -->
</div>
```
**CSS Selector**: `.desc-text[itemprop='description']`
**Location**: Within tab content (tab-description)

#### 2.2.5 Genres
```html
<a href="https://novelbin.com/genre/action">Action</a>,
<a href="https://novelbin.com/genre/adventure">Adventure</a>,
<!-- More genres -->
```
**CSS Selector**: `.info-meta a[href*='/genre/']`
**Extraction**: Text content of each link

#### 2.2.6 Tags
```html
<div class="tag-container">
    <h3>Tag:</h3>
    <a href="https://novelbin.com/tag/ADAPTED TO ANIME">Adapted to anime</a>,
    <a href="https://novelbin.com/tag/ALIENS">Aliens</a>,
    <!-- More tags -->
</div>
```
**CSS Selector**: `.tag-container a`
**Extraction**: Text content of each link

#### 2.2.7 Status
```html
<a href="https://novelbin.com/sort/completed" class="text-primary">Completed</a>
```
**CSS Selector**: `.info-meta a[href*='/sort/']`
**Alternative**: Look for text containing "Status:" in `.info-meta li`

#### 2.2.8 Rating
```html
<span itemprop="ratingValue">8.7</span>
<span itemprop="reviewCount">6628</span>
```
**CSS Selector**: `[itemprop='ratingValue']`, `[itemprop='reviewCount']`

#### 2.2.9 Alternative Names
```html
<li>
    <h3>Alternative names: </h3>Siêu Thần Cơ Giới Sư, Transcendental Mechanic, 超神机械师
</li>
```
**CSS Selector**: `.info-meta li:contains('Alternative names:')`
**Extraction**: Text after the h3 element

### 2.3 Chapter List Discovery

#### 2.3.1 Chapter List Tab
The chapter list is typically in a tab system:
```html
<ul id="novel-detail-tabs" class="nav nav-tabs">
    <li><a href="#tab-chapters" data-toggle="tab">Chapter List</a></li>
</ul>
<div class="tab-content">
    <div id="tab-chapters" class="tab-pane">
        <!-- Chapter list content -->
    </div>
</div>
```

#### 2.3.2 Chapter Links
```html
<ul class="list-chapter">
    <li><a href="/b/the-legendary-mechanic/chapter-1" title="Chapter 1 - Rebirth">Chapter 1 - Rebirth</a></li>
    <li><a href="/b/the-legendary-mechanic/chapter-2" title="Chapter 2 - Mechanic">Chapter 2 - Mechanic</a></li>
</ul>
```
**CSS Selector**: `#list-chapter ul.list-chapter li a`
**Alternative**: `.list-chapter a`, `#tab-chapters a[href*='/chapter-']`

#### 2.3.3 Latest Chapter Info
```html
<div class="l-chapter">
    <div class="item-value">
        <a class="chapter-title" href="https://novelbin.com/b/the-legendary-mechanic/chapter-1463">
            Chapter 1463 (END) - Final Relay, Destination Point (End)
        </a>
    </div>
</div>
```
**CSS Selector**: `.l-chapter .chapter-title`

## 3. Chapter Page Analysis

### 3.1 URL Pattern
```
https://novelbin.com/b/{novel-slug}/chapter-{number}
Example: https://novelbin.com/b/the-legendary-mechanic/chapter-2
```

### 3.2 Chapter Content Extraction

#### 3.2.1 Chapter Title
```html
<a class="chr-title" href="https://novelbin.com/b/the-legendary-mechanic/chapter-2" 
   title="Chapter 2 - Mechanic">
    <span class="chr-text">Chapter 2 - Mechanic</span>
</a>
```
**CSS Selector**: `a.chr-title`
**Attribute**: `title` or text content of `.chr-text`

#### 3.2.2 Chapter Content
```html
<div id="chr-content" class="chr-c" style="...">
    <div id="pf-15552-1"><!-- Ad content to remove --></div>
    <p>Chapter content paragraph 1</p>
    <h4>Chapter 2: Mechanic</h4>
    <p><strong>Translator:</strong> MJ_ <strong>Editor:</strong> Millman97</p>
    <p>The blood test results were compiled quickly.</p>
    <!-- More content -->
</div>
```
**CSS Selector**: `#chr-content`
**Content Type**: Mixed HTML with paragraphs, headers, and formatting

#### 3.2.3 Navigation Elements
```html
<div class="chr-nav">
    <a href="/b/the-legendary-mechanic/chapter-1" id="prev_chap">Prev Chapter</a>
    <a href="/b/the-legendary-mechanic/chapter-3" id="next_chap">Next Chapter</a>
</div>
```
**CSS Selector**: `#prev_chap`, `#next_chap`

### 3.3 Content Cleaning Requirements

#### 3.3.1 Elements to Remove
- **Advertisements**: `div[id^='pf-']`
- **Scripts**: `script` tags
- **Navigation**: `.chr-nav`, `.breadcrumb`
- **Comments**: HTML comments
- **Empty elements**: Empty `p`, `div` tags

#### 3.3.2 Elements to Preserve
- **Paragraphs**: `p` tags
- **Headers**: `h1`, `h2`, `h3`, `h4` tags
- **Formatting**: `strong`, `em`, `i`, `b` tags
- **Line breaks**: `br` tags (convert to newlines)

#### 3.3.3 Content Processing
```python
def clean_chapter_content(soup):
    # Remove advertisements
    for ad in soup.find_all('div', id=lambda x: x and x.startswith('pf-')):
        ad.decompose()
    
    # Remove scripts and navigation
    for element in soup.find_all(['script', 'nav', '.chr-nav']):
        element.decompose()
    
    # Extract and clean text
    content = soup.get_text(separator='\n\n', strip=True)
    return content
```

## 4. Provider Configuration

### 4.1 Complete Selector Mapping
```python
NOVELBIN_SELECTORS = {
    # Novel metadata
    "title": "h3.title[itemprop='name']",
    "author": ".info-meta a[href*='/a/']",
    "description": ".desc-text[itemprop='description']",
    "cover_image": "meta[property='og:image']",
    "genres": ".info-meta a[href*='/genre/']",
    "tags": ".tag-container a",
    "status": ".info-meta a[href*='/sort/']",
    "rating": "[itemprop='ratingValue']",
    "rating_count": "[itemprop='reviewCount']",
    
    # Chapter discovery
    "chapter_list": "#list-chapter ul.list-chapter li a",
    "chapter_list_alt": "#tab-chapters a[href*='/chapter-']",
    "latest_chapter": ".l-chapter .chapter-title",
    
    # Chapter content
    "chapter_title": "a.chr-title",
    "chapter_content": "#chr-content",
    "prev_chapter": "#prev_chap",
    "next_chapter": "#next_chap",
    
    # Navigation
    "breadcrumb": ".breadcrumb",
    "novel_link": ".novel-link"
}
```

### 4.2 Content Cleaning Configuration
```python
CONTENT_CLEANING = {
    "remove_selectors": [
        "div[id^='pf-']",      # Advertisements
        "script",              # JavaScript
        ".chr-nav",            # Navigation
        ".breadcrumb",         # Breadcrumb
        ".advertisement",      # Ad containers
        "[class*='ad-']"       # Ad-related classes
    ],
    "preserve_selectors": [
        "p",                   # Paragraphs
        "h1", "h2", "h3", "h4", # Headers
        "strong", "em", "i", "b", # Formatting
        "br"                   # Line breaks
    ],
    "text_processing": {
        "remove_empty_lines": True,
        "normalize_whitespace": True,
        "preserve_paragraph_breaks": True
    }
}
```

## 5. Edge Cases and Considerations

### 5.1 Dynamic Content Loading
- Some chapter lists may be loaded via AJAX
- Monitor network requests for additional endpoints
- Implement pagination handling for large chapter lists

### 5.2 Alternative Layouts
- Different novels may have slightly different layouts
- Implement fallback selectors for robustness
- Handle missing elements gracefully

### 5.3 Rate Limiting Considerations
- Implement delays between requests (0.5-1 second)
- Monitor for rate limiting responses
- Implement exponential backoff for errors

### 5.4 Error Handling
- Handle missing chapters gracefully
- Validate extracted content before processing
- Provide meaningful error messages for debugging

## 6. Testing Strategy

### 6.1 Test Cases
- **Complete novels**: Test with fully available novels
- **Ongoing novels**: Test with incomplete series
- **Different genres**: Ensure selectors work across genres
- **Various lengths**: Test short and long novels
- **Edge cases**: Missing metadata, broken chapters

### 6.2 Validation Checks
- Verify all metadata fields are extracted
- Ensure chapter order is correct
- Validate content cleaning removes ads
- Check that formatting is preserved

### 6.3 Monitoring
- Track extraction success rates
- Monitor for site structure changes
- Log failed extractions for analysis
- Implement automated testing with real data

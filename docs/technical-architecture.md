# Web Novel Scraper - Technical Architecture

## 1. System Overview

### 1.1 Architecture Pattern
The system follows a **modular, plugin-based architecture** with clear separation of concerns:
- **Core Framework**: Abstract base classes and common functionality
- **Provider Plugins**: Site-specific implementation modules
- **Processing Pipeline**: Sequential data transformation stages
- **Output Generators**: Format-specific output creation

### 1.2 Design Principles
- **Single Responsibility**: Each module has a focused purpose
- **Open/Closed**: Open for extension (new providers), closed for modification
- **Dependency Inversion**: Depend on abstractions, not concrete implementations
- **Interface Segregation**: Small, focused interfaces for different concerns

## 2. System Components

### 2.1 Core Framework (`core/`)

#### 2.1.1 Base Scraper (`base_scraper.py`)
```python
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import aiohttp

class BaseNovelScraper(ABC):
    """Abstract base class defining the scraper interface."""
    
    def __init__(self, config: dict, session: aiohttp.ClientSession):
        self.config = config
        self.session = session
        self.base_url = config.get("base_url")
    
    @abstractmethod
    async def get_novel_metadata(self, novel_url: str) -> Optional[Dict[str, any]]:
        """Extract novel metadata from main page."""
        pass
    
    @abstractmethod
    async def get_chapter_list(self, novel_url: str) -> List[Dict[str, str]]:
        """Get list of all chapters with titles and URLs."""
        pass
    
    @abstractmethod
    async def scrape_chapter_content(self, chapter_url: str) -> Optional[Dict[str, str]]:
        """Extract chapter title and content."""
        pass
```

#### 2.1.2 Data Models (`models.py`)
```python
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

@dataclass
class NovelMetadata:
    title: str
    author: str
    description: str
    cover_url: Optional[str]
    genres: List[str]
    tags: List[str]
    status: str
    source_url: str
    publication_date: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    chapter_count: Optional[int] = None
    rating: Optional[float] = None

@dataclass
class ChapterData:
    title: str
    content: str
    url: str
    chapter_number: Optional[int] = None
    word_count: Optional[int] = None

@dataclass
class ScrapingProgress:
    total_chapters: int
    completed_chapters: int
    failed_chapters: List[str]
    start_time: datetime
    estimated_completion: Optional[datetime] = None
```

#### 2.1.3 Image Processor (`image_processor.py`)
```python
async def download_and_process_cover(
    session: aiohttp.ClientSession,
    cover_url: str,
    output_dir: str,
    config: dict,
    novel_title: str
) -> Optional[str]:
    """Download, resize, and optimize cover image."""
    
def create_placeholder_cover(
    output_dir: str, 
    title: str, 
    config: dict
) -> str:
    """Generate placeholder cover when original unavailable."""
```

#### 2.1.4 Markdown Generator (`markdown_generator.py`)
```python
def generate_markdown(
    metadata: NovelMetadata,
    chapters: List[ChapterData],
    output_dir: str,
    css_path: str,
    cover_path: str
) -> str:
    """Generate EPUB-optimized markdown with YAML front matter."""
```

#### 2.1.5 EPUB Generator (`epub_generator.py`)
```python
def generate_epub(
    markdown_file: str, 
    epub_output_path: str
) -> Optional[str]:
    """Convert markdown to EPUB using Pandoc."""

def create_epub_css(
    output_dir: str, 
    template_path: str
) -> Optional[str]:
    """Create custom CSS for EPUB styling."""
```

### 2.2 Provider System (`providers/`)

#### 2.2.1 Provider Structure
```
providers/
├── __init__.py
├── novelbin/
│   ├── __init__.py
│   ├── config.py        # Provider configuration
│   └── scraper.py       # NovelBin implementation
└── [future_provider]/
    ├── __init__.py
    ├── config.py
    └── scraper.py
```

#### 2.2.2 Provider Configuration (`providers/novelbin/config.py`)
```python
PROVIDER_CONFIG = {
    "name": "NovelBin",
    "base_url": "https://novelbin.com",
    "selectors": {
        "title": "h3.title[itemprop='name']",
        "author": ".info-meta a[href*='/a/']",
        "description": ".desc-text[itemprop='description']",
        "cover_image": "meta[property='og:image']",
        "genres": ".info-meta a[href*='/genre/']",
        "tags": ".tag-container a",
        "status": ".info-meta a[href*='/sort/']",
        "chapter_list": "#list-chapter ul.list-chapter li a",
        "chapter_content": "#chr-content",
        "chapter_title": "a.chr-title"
    },
    "rate_limit_delay": 0.5,
    "max_retries": 3,
    "timeout": 30,
    "cover_processing": {
        "target_size": (600, 800),
        "quality": 85,
        "format": "JPEG"
    },
    "content_cleaning": {
        "remove_ads": ["div[id^='pf-']", ".advertisement"],
        "remove_navigation": [".chr-nav", ".breadcrumb"],
        "preserve_formatting": ["p", "h1", "h2", "h3", "h4", "strong", "em"]
    }
}
```

#### 2.2.3 Provider Implementation (`providers/novelbin/scraper.py`)
```python
class NovelBinScraper(BaseNovelScraper):
    """NovelBin-specific scraper implementation."""
    
    async def get_novel_metadata(self, novel_url: str) -> Optional[NovelMetadata]:
        """Extract metadata from NovelBin novel page."""
        
    async def get_chapter_list(self, novel_url: str) -> List[Dict[str, str]]:
        """Get chapter list from NovelBin chapter tab."""
        
    async def scrape_chapter_content(self, chapter_url: str) -> Optional[ChapterData]:
        """Extract chapter content from NovelBin chapter page."""
        
    async def _clean_content(self, soup: BeautifulSoup) -> str:
        """Clean and format chapter content."""
        
    async def _handle_pagination(self, novel_url: str) -> List[str]:
        """Handle paginated chapter lists."""
```

### 2.3 Processing Pipeline

#### 2.3.1 Pipeline Stages
1. **Input Validation**: Validate URLs and parameters
2. **Provider Selection**: Choose appropriate provider based on URL
3. **Metadata Extraction**: Get novel information
4. **Chapter Discovery**: Find all available chapters
5. **Concurrent Processing**: Download chapters in parallel
6. **Content Cleaning**: Remove ads and format content
7. **Asset Processing**: Download and process images
8. **Output Generation**: Create markdown and EPUB

#### 2.3.2 Concurrency Management
```python
class ConcurrentProcessor:
    def __init__(self, max_workers: int = 10, rate_limit: float = 0.5):
        self.max_workers = max_workers
        self.rate_limit = rate_limit
        self.semaphore = asyncio.Semaphore(max_workers)
    
    async def process_chapters(
        self, 
        scraper: BaseNovelScraper, 
        chapter_urls: List[str]
    ) -> List[ChapterData]:
        """Process chapters concurrently with rate limiting."""
```

### 2.4 Configuration System

#### 2.4.1 Configuration Hierarchy
```
config/
├── default.yaml         # Default settings
├── providers/
│   ├── novelbin.yaml   # Provider-specific settings
│   └── [others].yaml
└── user.yaml           # User customizations
```

#### 2.4.2 Configuration Schema
```python
@dataclass
class ScraperConfig:
    output_dir: str = "output"
    max_workers: int = 10
    rate_limit: float = 0.5
    timeout: int = 30
    max_retries: int = 3
    
    # Output settings
    generate_epub: bool = True
    generate_markdown: bool = True
    cover_processing: bool = True
    
    # Quality settings
    image_quality: int = 85
    content_cleaning: bool = True
    preserve_formatting: bool = True
```

## 3. Data Flow Architecture

### 3.1 High-Level Flow
```
URL Input → Provider Selection → Metadata Extraction → Chapter Discovery
    ↓
Chapter Processing (Concurrent) → Content Cleaning → Asset Processing
    ↓
Markdown Generation → EPUB Generation → Output Files
```

### 3.2 Error Handling Flow
```
Error Detected → Classify Error Type → Apply Recovery Strategy
    ↓
Retry Logic → Fallback Options → User Notification → Continue/Abort
```

### 3.3 Progress Tracking Flow
```
Initialize Progress → Update on Completion → Calculate ETA → Display Status
    ↓
Save State → Enable Resume → Final Report
```

## 4. Security and Performance Considerations

### 4.1 Security Measures
- **Input Validation**: Sanitize all user inputs and URLs
- **Rate Limiting**: Respect server resources and avoid IP blocking
- **Error Handling**: Prevent information leakage through error messages
- **Dependency Management**: Use trusted libraries with security updates

### 4.2 Performance Optimizations
- **Async Processing**: Non-blocking I/O for network operations
- **Connection Pooling**: Reuse HTTP connections
- **Memory Management**: Stream processing for large content
- **Caching**: Cache metadata and chapter lists

### 4.3 Scalability Considerations
- **Modular Design**: Easy to add new providers
- **Configuration-Driven**: Adapt to site changes without code changes
- **Resource Management**: Configurable limits for different environments
- **State Management**: Support for distributed processing (future)

## 5. Testing Strategy

### 5.1 Unit Testing
- **Core Components**: Test each module independently
- **Provider Logic**: Mock HTTP responses for consistent testing
- **Data Models**: Validate data structures and transformations
- **Utility Functions**: Test helper functions and utilities

### 5.2 Integration Testing
- **End-to-End**: Complete scraping workflow
- **Provider Integration**: Real provider testing with rate limiting
- **Output Validation**: Verify generated files are valid
- **Error Scenarios**: Test error handling and recovery

### 5.3 Performance Testing
- **Load Testing**: Test with large novels (1000+ chapters)
- **Concurrency Testing**: Verify thread safety and resource usage
- **Memory Testing**: Monitor memory usage during processing
- **Network Testing**: Test with various network conditions

## 6. Deployment and Distribution

### 6.1 Package Structure
```
wn-dl/
├── setup.py
├── requirements.txt
├── README.md
├── src/
│   └── wn_dl/
│       ├── __init__.py
│       ├── cli.py
│       ├── core/
│       ├── providers/
│       └── templates/
├── tests/
├── docs/
└── examples/
```

### 6.2 Installation Methods
- **PyPI Package**: `pip install wn-dl`
- **Source Installation**: `pip install -e .`
- **Docker Container**: Containerized deployment option
- **Standalone Executable**: PyInstaller for non-Python users

### 6.3 Dependencies Management
- **Core Dependencies**: Minimal required packages
- **Optional Dependencies**: Provider-specific or feature-specific
- **Version Pinning**: Ensure compatibility and reproducibility
- **Dependency Injection**: Allow custom implementations

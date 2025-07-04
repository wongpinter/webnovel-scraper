# Web Novel Scraper - Project Structure

## 1. Directory Layout

```
wn-dl/
├── README.md                    # Project overview and quick start
├── LICENSE                     # Project license
├── setup.py                    # Package installation configuration
├── requirements.txt            # Python dependencies
├── requirements-dev.txt        # Development dependencies
├── pyproject.toml             # Modern Python project configuration
├── .gitignore                 # Git ignore patterns
├── .github/                   # GitHub workflows and templates
│   ├── workflows/
│   │   ├── ci.yml            # Continuous integration
│   │   └── release.yml       # Release automation
│   └── ISSUE_TEMPLATE.md     # Issue template
│
├── src/                       # Source code directory
│   └── wn_dl/                # Main package
│       ├── __init__.py       # Package initialization
│       ├── __main__.py       # Entry point for python -m wn_dl
│       ├── cli.py            # Command line interface
│       ├── config.py         # Configuration management
│       ├── exceptions.py     # Custom exceptions
│       ├── utils.py          # Utility functions
│       │
│       ├── core/             # Core framework
│       │   ├── __init__.py
│       │   ├── base_scraper.py      # Abstract base scraper
│       │   ├── models.py            # Data models
│       │   ├── processor.py         # Main processing logic
│       │   ├── image_processor.py   # Cover image handling
│       │   ├── markdown_generator.py # Markdown creation
│       │   ├── epub_generator.py    # EPUB generation
│       │   └── progress.py          # Progress tracking
│       │
│       ├── providers/        # Provider implementations
│       │   ├── __init__.py
│       │   ├── registry.py   # Provider registration
│       │   ├── novelbin/     # NovelBin provider
│       │   │   ├── __init__.py
│       │   │   ├── config.py        # Provider configuration
│       │   │   └── scraper.py       # Scraper implementation
│       │   └── base/         # Base provider utilities
│       │       ├── __init__.py
│       │       └── utils.py         # Common provider utilities
│       │
│       └── templates/        # Templates and assets
│           ├── epub.css      # EPUB styling
│           ├── cover.html    # Cover page template
│           └── toc.html      # Table of contents template
│
├── tests/                    # Test suite
│   ├── __init__.py
│   ├── conftest.py          # Pytest configuration
│   ├── fixtures/            # Test data and fixtures
│   │   ├── html/           # Sample HTML files
│   │   ├── configs/        # Test configurations
│   │   └── expected/       # Expected output files
│   ├── unit/               # Unit tests
│   │   ├── test_core/
│   │   ├── test_providers/
│   │   └── test_utils/
│   ├── integration/        # Integration tests
│   │   ├── test_end_to_end.py
│   │   └── test_providers.py
│   └── performance/        # Performance tests
│       └── test_benchmarks.py
│
├── docs/                   # Documentation
│   ├── requirements.md     # Requirements document
│   ├── technical-architecture.md # Technical architecture
│   ├── implementation-plan.md     # Implementation plan
│   ├── html-structure-analysis.md # HTML analysis
│   ├── project-structure.md       # This document
│   ├── user-guide.md       # User documentation
│   ├── developer-guide.md  # Developer documentation
│   ├── api-reference.md    # API documentation
│   └── troubleshooting.md  # Common issues and solutions
│
├── examples/               # Usage examples
│   ├── basic_usage.py     # Simple scraping example
│   ├── custom_provider.py # Custom provider example
│   ├── batch_processing.py # Batch processing example
│   └── config_examples/   # Configuration examples
│       ├── basic.yaml
│       ├── advanced.yaml
│       └── provider_custom.yaml
│
├── scripts/               # Development and utility scripts
│   ├── setup_dev.py      # Development environment setup
│   ├── run_tests.py      # Test runner script
│   ├── build_docs.py     # Documentation builder
│   └── release.py        # Release preparation script
│
└── config/               # Default configuration files
    ├── default.yaml      # Default application settings
    ├── providers/        # Provider configurations
    │   ├── novelbin.yaml
    │   └── template.yaml # Template for new providers
    └── logging.yaml      # Logging configuration
```

## 2. Package Structure Details

### 2.1 Main Package (`src/wn_dl/`)

#### 2.1.1 Core Files
- **`__init__.py`**: Package version, main exports
- **`__main__.py`**: Entry point for `python -m wn_dl`
- **`cli.py`**: Command-line interface using argparse or click
- **`config.py`**: Configuration loading and management
- **`exceptions.py`**: Custom exception classes
- **`utils.py`**: Common utility functions

#### 2.1.2 Core Module (`core/`)
```python
# core/__init__.py
from .base_scraper import BaseNovelScraper
from .models import NovelMetadata, ChapterData, ScrapingProgress
from .processor import NovelProcessor
from .image_processor import ImageProcessor
from .markdown_generator import MarkdownGenerator
from .epub_generator import EPUBGenerator

__all__ = [
    'BaseNovelScraper',
    'NovelMetadata', 'ChapterData', 'ScrapingProgress',
    'NovelProcessor',
    'ImageProcessor', 'MarkdownGenerator', 'EPUBGenerator'
]
```

#### 2.1.3 Providers Module (`providers/`)
```python
# providers/__init__.py
from .registry import ProviderRegistry
from .novelbin import NovelBinScraper

# Auto-register providers
registry = ProviderRegistry()
registry.register('novelbin', NovelBinScraper)

__all__ = ['ProviderRegistry', 'registry']
```

### 2.2 Configuration Structure

#### 2.2.1 Default Configuration (`config/default.yaml`)
```yaml
# Application settings
app:
  name: "wn-dl"
  version: "1.0.0"
  
# Output settings
output:
  directory: "./output"
  formats: ["markdown", "epub"]
  create_subdirs: true
  
# Processing settings
processing:
  max_workers: 10
  rate_limit: 0.5
  timeout: 30
  max_retries: 3
  
# Image processing
images:
  download_covers: true
  target_size: [600, 800]
  quality: 85
  format: "JPEG"
  
# EPUB settings
epub:
  chapter_level: 2
  include_toc: true
  custom_css: true
```

#### 2.2.2 Provider Configuration (`config/providers/novelbin.yaml`)
```yaml
provider:
  name: "NovelBin"
  base_url: "https://novelbin.com"
  
selectors:
  title: "h3.title[itemprop='name']"
  author: ".info-meta a[href*='/a/']"
  description: ".desc-text[itemprop='description']"
  cover_image: "meta[property='og:image']"
  genres: ".info-meta a[href*='/genre/']"
  tags: ".tag-container a"
  status: ".info-meta a[href*='/sort/']"
  chapter_list: "#list-chapter ul.list-chapter li a"
  chapter_content: "#chr-content"
  chapter_title: "a.chr-title"
  
settings:
  rate_limit: 0.5
  max_retries: 3
  timeout: 30
  
content_cleaning:
  remove_selectors:
    - "div[id^='pf-']"
    - "script"
    - ".chr-nav"
    - ".breadcrumb"
  preserve_formatting: true
```

### 2.3 Test Structure

#### 2.3.1 Test Organization
```python
# tests/conftest.py
import pytest
from wn_dl.core.models import NovelMetadata
from wn_dl.providers.novelbin import NovelBinScraper

@pytest.fixture
def sample_novel_metadata():
    return NovelMetadata(
        title="Test Novel",
        author="Test Author",
        description="Test description",
        # ... other fields
    )

@pytest.fixture
def mock_scraper():
    return NovelBinScraper(config={})
```

#### 2.3.2 Test Categories
- **Unit Tests**: Test individual functions and classes
- **Integration Tests**: Test component interactions
- **Performance Tests**: Benchmark performance and memory usage
- **End-to-End Tests**: Test complete workflows

### 2.4 Documentation Structure

#### 2.4.1 User Documentation
- **User Guide**: Installation, basic usage, configuration
- **API Reference**: Complete API documentation
- **Troubleshooting**: Common issues and solutions
- **Examples**: Practical usage examples

#### 2.4.2 Developer Documentation
- **Developer Guide**: Contributing, development setup
- **Architecture**: Technical design and decisions
- **Provider Development**: How to add new providers
- **Testing Guide**: Running and writing tests

## 3. File Templates

### 3.1 Python Module Template
```python
"""
Module description.

This module provides...
"""

from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)

class ExampleClass:
    """Example class with proper documentation."""
    
    def __init__(self, config: Dict):
        """Initialize the class.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
    
    def example_method(self, param: str) -> Optional[str]:
        """Example method with type hints and documentation.
        
        Args:
            param: Description of parameter
            
        Returns:
            Description of return value
            
        Raises:
            ValueError: When parameter is invalid
        """
        if not param:
            raise ValueError("Parameter cannot be empty")
        
        logger.debug(f"Processing parameter: {param}")
        return param.upper()
```

### 3.2 Test Module Template
```python
"""
Tests for example module.
"""

import pytest
from unittest.mock import Mock, patch

from wn_dl.example_module import ExampleClass

class TestExampleClass:
    """Test cases for ExampleClass."""
    
    def test_initialization(self):
        """Test class initialization."""
        config = {"key": "value"}
        instance = ExampleClass(config)
        assert instance.config == config
    
    def test_example_method_success(self):
        """Test successful method execution."""
        instance = ExampleClass({})
        result = instance.example_method("test")
        assert result == "TEST"
    
    def test_example_method_empty_param(self):
        """Test method with empty parameter."""
        instance = ExampleClass({})
        with pytest.raises(ValueError):
            instance.example_method("")
    
    @patch('wn_dl.example_module.logger')
    def test_logging(self, mock_logger):
        """Test logging functionality."""
        instance = ExampleClass({})
        instance.example_method("test")
        mock_logger.debug.assert_called_once()
```

### 3.3 Configuration Template
```yaml
# Provider configuration template
provider:
  name: "ProviderName"
  base_url: "https://example.com"
  description: "Provider description"
  
selectors:
  # Novel metadata selectors
  title: "selector for title"
  author: "selector for author"
  description: "selector for description"
  cover_image: "selector for cover"
  
  # Chapter selectors
  chapter_list: "selector for chapter list"
  chapter_content: "selector for chapter content"
  chapter_title: "selector for chapter title"
  
settings:
  rate_limit: 1.0
  max_retries: 3
  timeout: 30
  user_agent: "Custom User Agent"
  
content_cleaning:
  remove_selectors:
    - "selector for ads"
    - "selector for navigation"
  preserve_formatting: true
  normalize_whitespace: true
```

## 4. Development Workflow

### 4.1 Setup Commands
```bash
# Clone repository
git clone <repository-url>
cd wn-dl

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Install development dependencies
pip install -r requirements-dev.txt
pip install -e .

# Run tests
python -m pytest

# Run linting
flake8 src/ tests/
black src/ tests/
mypy src/
```

### 4.2 Development Guidelines
- Follow PEP 8 style guidelines
- Use type hints for all functions
- Write comprehensive docstrings
- Maintain test coverage >80%
- Use meaningful commit messages
- Create feature branches for new work

### 4.3 Release Process
1. Update version in `setup.py` and `__init__.py`
2. Update `CHANGELOG.md`
3. Run full test suite
4. Create release tag
5. Build and upload to PyPI
6. Update documentation

## 5. Deployment Considerations

### 5.1 Package Distribution
- **PyPI**: Primary distribution method
- **GitHub Releases**: Source distributions
- **Docker**: Containerized deployment option
- **Conda**: Alternative package manager

### 5.2 Installation Methods
```bash
# PyPI installation
pip install wn-dl

# Development installation
pip install -e .

# With optional dependencies
pip install wn-dl[dev]
pip install wn-dl[docs]
```

### 5.3 System Requirements
- Python 3.8+
- Pandoc (for EPUB generation)
- Internet connection
- 100MB+ free disk space

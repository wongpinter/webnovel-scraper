# Web Novel Scraper - Requirements Document

## 1. Project Overview

### 1.1 Purpose
Build a modular, extensible web novel scraper that can extract content from multiple web novel provider sites and generate well-formatted output files (Markdown and EPUB).

### 1.2 Goals
- Create a robust, maintainable scraper framework
- Support multiple web novel providers through a plugin system
- Generate high-quality EPUB files optimized for e-readers
- Provide concurrent processing for efficient scraping
- Ensure respectful scraping with rate limiting and error handling

### 1.3 Target Users
- Web novel readers who want offline access
- Developers who need a framework for content extraction
- Users who prefer EPUB format for e-reader compatibility

## 2. Functional Requirements

### 2.1 Core Scraping Features
- **Novel Metadata Extraction**: Extract title, author, description, cover image, genres, tags, status, publication info
- **Chapter Discovery**: Automatically discover and list all available chapters
- **Content Extraction**: Extract clean chapter content with proper formatting
- **Cover Image Processing**: Download, resize, and optimize cover images for EPUB
- **Content Cleaning**: Remove ads, navigation elements, and irrelevant content

### 2.2 Output Generation
- **Markdown Generation**: Create EPUB-optimized markdown with proper metadata
- **EPUB Creation**: Generate valid EPUB3 files using Pandoc
- **Custom Styling**: Apply custom CSS for better reading experience
- **Metadata Preservation**: Include all novel metadata in EPUB format

### 2.3 Provider System
- **Modular Architecture**: Support pluggable provider-specific scrapers
- **Configuration Management**: Provider-specific configurations for selectors and settings
- **Base Framework**: Abstract base classes defining scraper interface
- **Easy Extension**: Simple process to add new providers

### 2.4 User Interface
- **Command Line Interface**: Full-featured CLI with options and progress reporting
- **Configuration Options**: Customizable settings for output format, quality, etc.
- **Progress Tracking**: Real-time progress updates during scraping
- **Resume Capability**: Ability to resume interrupted scraping sessions

## 3. Technical Requirements

### 3.1 Platform and Language
- **Language**: Python 3.8+
- **Platform**: Cross-platform (Windows, macOS, Linux)
- **Dependencies**: Minimal external dependencies with clear installation process

### 3.2 Core Libraries
- **HTTP Client**: cloudscraper (Cloudflare bypass)
- **HTML Parsing**: BeautifulSoup4 or lxml
- **Async Processing**: asyncio/aiohttp for concurrency
- **Image Processing**: Pillow (PIL) for cover image handling
- **EPUB Generation**: Pandoc for markdown to EPUB conversion
- **Progress Display**: Rich library for enhanced console output

### 3.3 Performance Requirements
- **Concurrent Processing**: Support for concurrent chapter downloads
- **Rate Limiting**: Configurable delays between requests
- **Memory Efficiency**: Handle large novels without excessive memory usage
- **Error Recovery**: Robust error handling with retry mechanisms

### 3.4 Quality Requirements
- **Code Quality**: Clean, well-documented, maintainable code
- **Testing**: Comprehensive unit and integration tests
- **Logging**: Detailed logging for debugging and monitoring
- **Configuration**: Flexible configuration system for different use cases

## 4. Architecture Requirements

### 4.1 Modular Design
```
core/
├── base_scraper.py      # Abstract base class
├── epub_generator.py    # EPUB creation logic
├── image_processor.py   # Cover image handling
└── markdown_generator.py # Markdown creation

providers/
├── novelbin/
│   ├── config.py        # Provider configuration
│   └── scraper.py       # Implementation
└── [future providers]/

templates/
└── novel.css           # EPUB styling
```

### 4.2 Data Models
- **Novel Metadata**: Structured data for novel information
- **Chapter Data**: Title, content, and metadata for chapters
- **Configuration**: Provider-specific settings and selectors
- **Progress State**: Tracking for resume capability

### 4.3 Processing Pipeline
1. **Input Validation**: Validate URLs and parameters
2. **Metadata Extraction**: Get novel information
3. **Chapter Discovery**: Find all available chapters
4. **Content Processing**: Extract and clean chapter content
5. **Asset Processing**: Download and process cover images
6. **Output Generation**: Create markdown and EPUB files

## 5. Provider Requirements (NovelBin)

### 5.1 Target Site
- **Primary Provider**: NovelBin (novelbin.com)
- **Anti-Scraping**: Cloudflare protection (handled by cloudscraper)
- **Content Structure**: Bootstrap-based layout with specific CSS classes

### 5.2 Extraction Requirements
- **Novel Page**: Extract metadata from main novel page
- **Chapter List**: Discover chapters from chapter list tab
- **Chapter Content**: Extract clean content from individual chapter pages
- **Cover Images**: Download and process cover images
- **Error Handling**: Handle missing chapters, network errors, rate limits

## 6. Output Requirements

### 6.1 Markdown Format
- **YAML Front Matter**: Pandoc-compatible metadata
- **Chapter Structure**: Proper heading hierarchy (H2 for chapters)
- **Content Formatting**: Preserve paragraphs, emphasis, special characters
- **EPUB Optimization**: Page breaks, table of contents, cover integration

### 6.2 EPUB Format
- **EPUB3 Standard**: Valid, compatible EPUB files
- **Metadata**: Complete novel information in EPUB metadata
- **Cover Integration**: Embedded cover image
- **Custom Styling**: Professional typography and layout
- **Chapter Navigation**: Proper table of contents and navigation

## 7. Non-Functional Requirements

### 7.1 Performance
- **Concurrent Downloads**: 5-10 simultaneous chapter downloads
- **Rate Limiting**: Configurable delays (default 0.5-1 second)
- **Memory Usage**: Efficient memory management for large novels
- **Processing Speed**: Optimize for reasonable completion times

### 7.2 Reliability
- **Error Handling**: Graceful handling of network errors, missing content
- **Retry Logic**: Automatic retry with exponential backoff
- **Data Validation**: Validate extracted content and metadata
- **Resume Capability**: Save progress and resume interrupted sessions

### 7.3 Usability
- **Clear Documentation**: Comprehensive user and developer documentation
- **Intuitive CLI**: Easy-to-use command line interface
- **Progress Feedback**: Real-time progress updates and status information
- **Error Messages**: Clear, actionable error messages

### 7.4 Maintainability
- **Modular Code**: Clean separation of concerns
- **Extensible Design**: Easy to add new providers
- **Configuration**: Externalized configuration for easy updates
- **Testing**: Comprehensive test coverage

## 8. Constraints and Assumptions

### 8.1 Technical Constraints
- **Pandoc Dependency**: Requires Pandoc installation for EPUB generation
- **Python Version**: Minimum Python 3.8 for async features
- **Network Access**: Requires internet connection for scraping

### 8.2 Legal and Ethical Constraints
- **Respectful Scraping**: Implement rate limiting and respect robots.txt
- **Personal Use**: Tool intended for personal use and backup purposes
- **Copyright Awareness**: Users responsible for compliance with copyright laws

### 8.3 Assumptions
- **Site Stability**: Target sites maintain consistent structure
- **Content Availability**: Novels and chapters remain accessible
- **User Environment**: Users can install Python and dependencies

## 9. Success Criteria

### 9.1 Functional Success
- Successfully extract complete novels from NovelBin
- Generate valid, readable EPUB files
- Handle errors gracefully without data loss
- Support concurrent processing for improved performance

### 9.2 Quality Success
- Clean, maintainable codebase with good documentation
- Comprehensive test coverage (>80%)
- Positive user feedback on usability and reliability
- Easy extension for additional providers

### 9.3 Performance Success
- Complete novel scraping in reasonable time (< 30 minutes for 1000 chapters)
- Memory usage remains stable during large novel processing
- Error rate < 5% for successful chapter extraction
- Resume capability works reliably

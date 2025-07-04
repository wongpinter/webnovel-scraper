# Web Novel EPUB Processing Flow Documentation

## Overview

This document maps the complete flow from URL input to EPUB output, identifying all intermediate steps, data transformations, and optimization opportunities.

## Current Processing Architecture

### 1. Entry Points

**CLI Entry Point**: `src/wn_dl/cli.py`

* User provides novel URL via command line
* Configuration loaded from YAML files
* Progress tracking initialized with Rich console

**Main Entry Point**: `src/wn_dl/__main__.py`

* Module execution entry point
* Delegates to CLI main function

### 2. Processing Pipeline

#### Phase 1: Initialization & Metadata Extraction

**Location**: `src/wn_dl/core/processor.py` - `process_novel()`

```
URL Input → Scraper Detection → Metadata Extraction → Chapter List Discovery
```

**Steps**:
1. **Scraper Selection**: Auto-detect provider based on URL domain
2. **Metadata Extraction**: Extract novel title, author, description, cover URL, genres
3. **Chapter Discovery**: Get complete list of chapter URLs and titles
4. **Progress Initialization**: Set up tracking for total chapters

**Data Storage**: All in memory as `NovelMetadata` and chapter list objects

#### Phase 2: Concurrent Chapter Scraping

**Location**: `src/wn_dl/core/processor.py` - `_scrape_chapters_concurrent()`

```
Chapter URLs → Concurrent Scraping → ChapterData Objects → Memory Storage
```

**Process**:
* **Chunked Processing**: Chapters processed in configurable chunks (default: 50)
* **Concurrent Workers**: Configurable semaphore-limited workers (default: 10)
* **Rate Limiting**: Built-in rate limiting and retry logic
* **Error Handling**: Failed chapters logged but don't stop processing

**Data Flow**:

```
Chapter URL → HTTP Request → HTML Content → Content Extraction → ChapterData Object
```

**Memory Usage**: All chapters stored in memory simultaneously as `ChapterData` objects

#### Phase 3: Markdown Generation

**Location**: `src/wn_dl/core/markdown_generator.py`

```
ChapterData Objects → Markdown Assembly → Single .md File
```

**Process**:
1. **YAML Front Matter**: Metadata converted to YAML header
2. **Title Page**: Generated from novel metadata
3. **Table of Contents**: Auto-generated chapter links (optional)
4. **Chapter Assembly**: All chapters concatenated with formatting
5. **File Output**: Single markdown file written to disk

**File Structure**:

```
output/
└── {novel_title}/
    ├── {novel_title}.md          # Complete novel in markdown
    ├── cover.jpg                 # Downloaded cover image
    └── {novel_title}.epub        # Final EPUB (if generated)
```

#### Phase 4: EPUB Generation

**Location**: `src/wn_dl/core/epub_generator.py`

```
Markdown File → Pandoc Processing → EPUB File
```

**Process**:
1. **CSS Generation**: Create default CSS file for styling
2. **Pandoc Command**: Build command with metadata and options
3. **External Process**: Execute Pandoc with 5-minute timeout
4. **File Output**: EPUB file generated in same directory

## Current Data Flow Diagram

```
┌─────────────┐    ┌──────────────┐    ┌─────────────────┐
│   URL Input │───▶│   Scraper    │───▶│    Metadata     │
└─────────────┘    │  Detection   │    │   Extraction    │
                   └──────────────┘    └─────────────────┘
                                                │
                   ┌──────────────┐    ┌─────────────────┐
                   │ Chapter List │◀───│  Chapter URLs   │
                   │  Discovery   │    │   Collection    │
                   └──────────────┘    └─────────────────┘
                           │
                   ┌──────────────┐    ┌─────────────────┐
                   │  Concurrent  │───▶│   ChapterData   │
                   │   Scraping   │    │    Objects      │
                   └──────────────┘    │  (In Memory)    │
                           │           └─────────────────┘
                   ┌──────────────┐             │
                   │   Markdown   │◀────────────┘
                   │  Generation  │
                   └──────────────┘
                           │
                   ┌──────────────┐    ┌─────────────────┐
                   │    Pandoc    │───▶│   EPUB File     │
                   │  Processing  │    │    Output       │
                   └──────────────┘    └─────────────────┘
```

## Memory and Storage Analysis

### Current Memory Usage

* **Peak Memory**: All chapters loaded simultaneously
* **Large Novels**: 1000+ chapters can consume significant RAM
* **No Streaming**: No chapter-by-chapter processing option

### Current File I/O

* **Minimal Disk Usage**: Only final markdown and EPUB files written
* **No Intermediate Files**: Chapters not saved individually
* **Single Write Operations**: Markdown written as single large file

## Performance Characteristics

### Strengths

* **Fast Processing**: Concurrent scraping with configurable workers
* **Memory Efficient Scraping**: Chunked processing prevents memory overflow
* **Robust Error Handling**: Advanced retry logic with exponential backoff

### Bottlenecks

* **Memory Consumption**: All chapters held in memory during processing
* **Single Markdown File**: Large novels create very large markdown files
* **Pandoc Dependency**: EPUB generation requires external tool
* **No Progress for EPUB**: User can't see Pandoc conversion progress

## Optimization Opportunities

### 1. Streaming Processing

* **Chapter-by-Chapter**: Process and write chapters individually
* **Reduced Memory**: Don't hold all chapters in memory
* **Incremental Progress**: Better progress tracking

### 2. Intermediate File Storage

* **Individual Chapter Files**: Save each chapter as separate markdown
* **Resume Capability**: Allow resuming interrupted downloads
* **Parallel Processing**: Enable parallel markdown and EPUB generation

### 3. Enhanced Progress Tracking

* **EPUB Generation Progress**: Track Pandoc conversion progress
* **Detailed Phases**: Show progress for each processing phase
* **ETA Calculation**: Better time estimates for large novels

### 4. Alternative EPUB Generation

* **Native Python**: Replace Pandoc with pure Python EPUB library
* **Streaming EPUB**: Generate EPUB without intermediate markdown
* **Custom Templates**: More control over EPUB structure and styling

## Proposed Enhanced Processing Flow

### Option 1: Chapter-by-Chapter Processing (Recommended)

```
URL Input → Metadata → Chapter Discovery → For Each Chapter:
    ├── Scrape Chapter
    ├── Save as Individual .md File
    ├── Update Progress
    └── Continue to Next
→ Compile All .md Files → Generate EPUB
```

**Benefits**:
* Lower memory usage
* Resume capability
* Better progress tracking
* Parallel processing opportunities

### Option 2: Streaming EPUB Generation

```
URL Input → Metadata → Chapter Discovery → Initialize EPUB → For Each Chapter:
    ├── Scrape Chapter
    ├── Add Directly to EPUB
    ├── Update Progress
    └── Continue to Next
→ Finalize EPUB
```

**Benefits**:
* No intermediate files
* Lowest memory usage
* Real-time EPUB building

## Implementation Recommendations

### Phase 1: Add Chapter File Storage

1. **Modify MarkdownGenerator**: Support individual chapter files
2. **Update Processor**: Save chapters as scraped
3. **Add Resume Logic**: Check existing files before scraping

### Phase 2: Enhanced Progress Tracking

1. **EPUB Progress**: Monitor Pandoc output for progress
2. **Phase Indicators**: Show current processing phase
3. **Better ETA**: Calculate based on actual chapter processing times

### Phase 3: Alternative EPUB Generation

1. **Evaluate Libraries**: Research Python EPUB libraries (ebooklib, etc.)
2. **Implement Native**: Replace Pandoc dependency
3. **Streaming Support**: Direct chapter-to-EPUB processing

## Current Configuration Impact

The current system can be enhanced while maintaining backward compatibility:

* **Existing Behavior**: Keep current in-memory processing as default
* **New Options**: Add configuration flags for enhanced processing
* **Gradual Migration**: Allow users to opt into new features

## File Structure Enhancements

### Current Structure

```
output/
└── {novel_title}/
    ├── {novel_title}.md
    ├── cover.jpg
    └── {novel_title}.epub
```

### Enhanced Structure

```
output/
└── {novel_title}/
    ├── chapters/
    │   ├── chapter_001.md
    │   ├── chapter_002.md
    │   └── ...
    ├── {novel_title}.md          # Compiled from chapters/
    ├── cover.jpg
    ├── metadata.json             # Novel metadata cache
    ├── progress.json             # Resume information
    └── {novel_title}.epub
```

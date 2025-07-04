# Web Novel Downloader (wn-dl)

A comprehensive tool for downloading and converting web novels to EPUB format with enhanced formatting and accessibility features.

## Features

- **Multi-provider support**: Download from various web novel platforms
- **EPUB generation**: Convert novels to high-quality EPUB files
- **Enhanced formatting**: Proper chapter breaks, typography, and accessibility
- **Configurable output**: Customize chapter title formats and styling
- **Robust scraping**: Handle rate limiting, retries, and error recovery

## Installation

```bash
pip install wn-dl
```

## Usage

```bash
# Download a novel
wn-dl https://example.com/novel-url

# Specify output directory
wn-dl https://example.com/novel-url --output ./novels

# Custom configuration
wn-dl https://example.com/novel-url --config custom-config.yaml
```

## Configuration

The tool supports extensive configuration options for:

- Chapter title formatting
- EPUB styling and fonts
- Rate limiting and retry behavior
- Output formats and structure

## EPUB Formatting Improvements

This version includes significant improvements to EPUB formatting:

1. **Configurable chapter titles**: Choose from multiple title formats
2. **Proper page breaks**: Chapters start on new pages
3. **Enhanced descriptions**: Proper paragraph formatting for novel descriptions
4. **Accessibility**: Uses Atkinson Hyperlegible font for better readability

## License

MIT License - see LICENSE file for details.

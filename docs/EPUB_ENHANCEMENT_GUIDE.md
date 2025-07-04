# EPUB Enhancement Guide

## Overview

The Web Novel Downloader now includes comprehensive EPUB enhancement features designed to create professional, accessible, and beautiful e-books with optimal readability.

## ✨ Key Features

### 🔤 **Custom Typography**
- **Atkinson Hyperlegible** font for main text
  - Designed specifically for enhanced readability
  - Excellent for readers with low vision
  - Clear, distinctive letterforms
- **FiraCode Nerd Font Mono** for code/monospace content
  - Programming ligatures support
  - Clear character distinction
  - Multiple weights available

### 📖 **Professional Formatting**
- **First-paragraph styling** - No indent after headings and scene breaks
- **Scene break detection** - Automatic formatting of `***`, `---`, etc.
- **Enhanced typography** - Smart quotes, em dashes, proper ellipsis
- **Dialogue formatting** - Proper quotation mark handling
- **Code block support** - Syntax highlighting with monospace fonts

### 📚 **Complete Metadata**
- Title, author, description
- Publication date, language, genres
- Tags, source URL, cover image
- Dublin Core metadata standards
- EPUB3 compliance

### 🎨 **Enhanced CSS**
- Modern EPUB3 standards
- Cross-platform e-reader compatibility
- Responsive design for different screen sizes
- Platform-specific overrides (Kindle, Kobo, etc.)
- Accessibility optimizations

## 🚀 Usage

### Basic EPUB Generation

```python
from wn_dl.core.epub_generator import EPUBGenerator

# Initialize with configuration
config = {
    'epub': {
        'custom_css': True,
        'include_toc': True,
        'chapter_level': 2
    }
}

generator = EPUBGenerator(config)

# Generate EPUB with enhanced features
epub_path = generator.generate_epub(
    markdown_file="novel.md",
    output_dir=Path("output"),
    novel_title="My Novel",
    metadata={
        "title": "My Novel",
        "author": "Author Name",
        "description": "Novel description",
        "genres": ["Fantasy", "Adventure"],
        "language": "en"
    }
)
```

### Enhanced Chapter Formatting

The system automatically handles:

```markdown
# Chapter 1: The Beginning

This first paragraph has no indent (first-paragraph class).

This regular paragraph has proper first-line indentation.

"Dialogue uses smart quotes," she said.

**Bold text** and *italic text* are properly formatted.

***

After scene breaks, paragraphs reset to no indent.

Code blocks use FiraCode Nerd Font:

```python
def example():
    return "Hello, World!"
```

## 🎯 Font Requirements

### Included Fonts

The system includes these fonts in `/src/wn_dl/templates/fonts/`:

**Atkinson Hyperlegible:**
- AtkinsonHyperlegible-Regular.ttf
- AtkinsonHyperlegible-Bold.ttf
- AtkinsonHyperlegible-Italic.ttf
- AtkinsonHyperlegible-BoldItalic.ttf

**FiraCode Nerd Font Mono:**
- FiraCodeNerdFontMono-Regular.ttf
- FiraCodeNerdFontMono-Bold.ttf
- (+ additional weights)

### Font Licensing

- **Atkinson Hyperlegible**: SIL Open Font License (free for all use)
- **FiraCode Nerd Font**: SIL Open Font License (free for all use)

Both fonts are legally embeddable in EPUB files for distribution.

## 🔧 Technical Details

### EPUB Structure

Generated EPUBs include:
- Embedded font files in `/EPUB/fonts/`
- Enhanced CSS in `/EPUB/styles/`
- Proper EPUB3 navigation
- Complete metadata in content.opf
- Cross-platform compatibility

### CSS Features

- CSS reset for consistent display
- @font-face declarations for custom fonts
- Professional paragraph styling
- Scene break formatting
- Platform-specific overrides
- Responsive design

### Pandoc Integration

The system uses Pandoc with:
- `--epub-embed-font` for font embedding
- `--metadata` for comprehensive metadata
- `--css` for custom styling
- `--toc` for table of contents
- EPUB3 output format

## 📱 E-Reader Compatibility

Tested and optimized for:
- **Kindle** (KF8 format with specific overrides)
- **Kobo** (with line-height fixes)
- **Adobe Digital Editions**
- **Calibre** viewer
- **Apple Books**
- **Google Play Books**

## 🎨 Customization

### CSS Customization

Edit `/src/wn_dl/templates/novel.css` to customize:
- Typography settings
- Color schemes (for non-night-mode readers)
- Spacing and margins
- Chapter heading styles

### Font Replacement

To use different fonts:
1. Replace font files in `/src/wn_dl/templates/fonts/`
2. Update @font-face declarations in CSS
3. Ensure proper licensing for embedding

## 🧪 Testing

Run the comprehensive test:

```bash
python comprehensive_test.py
```

This validates:
- Font embedding
- CSS integration
- Metadata handling
- Chapter formatting
- Typography enhancements

## 📋 Best Practices

1. **Always test** generated EPUBs in multiple readers
2. **Validate** using epubcheck when available
3. **Check fonts** are properly embedded
4. **Verify metadata** is complete and accurate
5. **Test accessibility** features work correctly

## 🆘 Troubleshooting

### Fonts Not Displaying
- Verify font files exist in templates/fonts/
- Check CSS font paths are correct
- Ensure Pandoc --epub-embed-font flags are working

### Formatting Issues
- Check first-paragraph classes are applied
- Verify scene breaks are detected correctly
- Test CSS compatibility with target e-readers

### Metadata Problems
- Ensure all required metadata fields are provided
- Check Dublin Core compliance
- Verify cover image paths are correct

## 📚 Resources

- [EPUB3 Specification](https://www.w3.org/publishing/epub3/)
- [Atkinson Hyperlegible Font](https://brailleinstitute.org/freefont)
- [FiraCode Font](https://github.com/tonsky/FiraCode)
- [Pandoc EPUB Documentation](https://pandoc.org/MANUAL.html#epub)

---

*This enhancement system creates professional, accessible EPUBs that provide an excellent reading experience across all devices and platforms.*

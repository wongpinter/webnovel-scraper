"""
Command Line Interface for Web Novel Scraper.

This module provides the main CLI entry point and argument parsing.
"""

import asyncio
import logging
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import click
import yaml
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text

from wn_dl import __version__
from wn_dl.config import get_config
from wn_dl.core.epub_generator import EPUBGenerator
from wn_dl.core.models import ScrapingProgress
from wn_dl.core.processor import NovelProcessor
from wn_dl.providers import list_providers, list_supported_domains

console = Console()
logger = logging.getLogger(__name__)


def setup_rich_logging(
    console: Console, verbose: bool = False, quiet: bool = False
) -> None:
    """
    Set up Rich logging handler that works well with progress bars.

    Args:
        console: Rich console instance
        verbose: Enable verbose logging
        quiet: Enable quiet mode (warnings only)
    """
    log_level = logging.DEBUG if verbose else logging.WARNING if quiet else logging.INFO

    # Configure Rich logging handler to work with progress bars
    rich_handler = RichHandler(
        console=console,
        show_time=True,
        show_path=False,
        rich_tracebacks=True,
        tracebacks_show_locals=verbose,
        markup=True,  # Enable Rich markup in log messages
        log_time_format="[%X]",  # Time format
    )

    # Set up logging with Rich handler
    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[rich_handler],
        force=True,  # Override any existing configuration
    )

    # Suppress some noisy loggers in quiet mode
    if quiet:
        logging.getLogger("urllib3").setLevel(logging.ERROR)
        logging.getLogger("aiohttp").setLevel(logging.ERROR)


@click.group()
@click.version_option(version=__version__, prog_name="wn-dl")
@click.option(
    "--with-info",
    is_flag=True,
    help="Show detailed logging information (default is silent mode)",
)
@click.option(
    "--config",
    "-c",
    help="Configuration file path",
    default=None,
)
@click.pass_context
def cli(ctx, with_info: bool, config: Optional[str]):
    """
    Web Novel Scraper - Download and convert web novels to EPUB format.

    A modular scraper that supports multiple web novel providers with
    concurrent processing and high-quality EPUB generation.
    """
    # Ensure context object exists
    ctx.ensure_object(dict)

    # Set up logging with Rich integration
    # Default is silent mode (quiet=True), unless --with-info is specified
    verbose = with_info
    quiet = not with_info

    setup_rich_logging(console, verbose, quiet)

    # Store configuration in context
    ctx.obj["verbose"] = verbose
    ctx.obj["quiet"] = quiet
    ctx.obj["with_info"] = with_info
    ctx.obj["config"] = config


@cli.command()
@click.option(
    "--url",
    "-u",
    help="URL of the novel to scrape",
    required=True,
)
@click.option(
    "--output",
    "-o",
    help="Output directory for generated files",
    default="./output",
    show_default=True,
)
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["markdown", "epub", "both"]),
    default="both",
    help="Output format",
    show_default=True,
)
@click.option(
    "--provider",
    "-p",
    help="Provider to use (auto-detected if not specified)",
    default=None,
)
@click.option(
    "--max-workers",
    "-w",
    type=int,
    help="Maximum concurrent workers",
    default=None,
)
@click.option(
    "--rate-limit",
    "-r",
    type=float,
    help="Rate limit in requests per second",
    default=None,
)
@click.option(
    "--no-cover",
    is_flag=True,
    help="Skip cover image download",
)
@click.pass_context
def scrape(
    ctx,
    url: str,
    output: str,
    output_format: str,
    provider: Optional[str],
    max_workers: Optional[int],
    rate_limit: Optional[float],
    no_cover: bool,
) -> None:
    """Scrape a novel from the given URL."""
    asyncio.run(
        _scrape_async(
            ctx, url, output, output_format, provider, max_workers, rate_limit, no_cover
        )
    )


async def _scrape_async(
    ctx,
    url: str,
    output: str,
    output_format: str,
    provider: Optional[str],
    max_workers: Optional[int],
    rate_limit: Optional[float],
    no_cover: bool,
) -> None:
    """Async implementation of scrape command."""
    verbose = ctx.obj.get("verbose", False)
    quiet = ctx.obj.get("quiet", False)
    config_file = ctx.obj.get("config")

    try:
        # Load configuration
        config = get_config(config_file)

        # Override config with CLI options
        if max_workers:
            config.setdefault("processing", {})["max_workers"] = max_workers
        if rate_limit:
            config.setdefault("processing", {})["rate_limit"] = rate_limit
        if no_cover:
            config.setdefault("images", {})["download_covers"] = False

        # For scrape command, automatically use EbookLib for EPUB generation
        config.setdefault("epub", {})["use_ebooklib"] = True

        # Determine output formats
        if output_format == "both":
            formats = ["markdown", "epub"]
        else:
            formats = [output_format]

        if not quiet:
            console.print(f"[green]Starting scraper for:[/green] {url}")
            console.print(f"[blue]Output directory:[/blue] {output}")
            console.print(f"[blue]Output formats:[/blue] {', '.join(formats)}")

            if provider:
                console.print(f"[blue]Provider:[/blue] {provider}")
            else:
                console.print("[blue]Provider:[/blue] Auto-detect")

        # Create processor and set up progress tracking
        processor = NovelProcessor(config)

        # Progress tracking with Rich integration
        progress_task = None
        progress_display = None

        if not quiet:
            # Create progress display that works with Rich logging
            progress_display = Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                TimeElapsedColumn(),
                console=console,
                transient=False,  # Keep progress visible
                refresh_per_second=4,  # Reasonable refresh rate
            )
            progress_display.start()
            progress_task = progress_display.add_task("Initializing...", total=100)

        def progress_callback(progress: ScrapingProgress):
            if progress_display and progress_task is not None:
                # Update progress description based on status
                if progress.status.value == "in_progress":
                    if progress.total_chapters > 0:
                        description = f"Scraping chapters ({progress.completed_chapters}/{progress.total_chapters})"
                    else:
                        description = "Discovering chapters..."
                elif progress.status.value == "completed":
                    description = f"Completed! ({progress.completed_chapters} chapters)"
                elif progress.status.value == "failed":
                    description = f"Failed after {progress.completed_chapters} chapters"
                else:
                    description = "Processing..."

                progress_display.update(
                    progress_task,
                    completed=progress.completed_chapters,
                    total=max(progress.total_chapters, 1),  # Avoid division by zero
                    description=description,
                )

                # Log significant progress milestones without interfering with progress bar
                if (
                    progress.completed_chapters > 0
                    and progress.completed_chapters % 50 == 0
                ):
                    logger = logging.getLogger("wn_dl.progress")
                    logger.info(
                        f"Progress milestone: {progress.completed_chapters}/{progress.total_chapters} chapters completed"
                    )

        # Process the novel with proper cleanup
        try:
            result = await processor.process_novel_enhanced(
                novel_url=url,
                output_dir=output,
                formats=formats,
                progress_callback=progress_callback,
                save_individual_chapters=False,  # Disable individual chapters to prevent duplication
                resume_existing=False,  # Disable resume to ensure clean scraping
            )
        finally:
            # Ensure progress display is properly stopped
            if progress_display:
                progress_display.stop()
                # Add a small delay to ensure clean output
                await asyncio.sleep(0.1)

        # Display results
        if result["success"]:
            if not quiet:
                console.print("\n[green]✅ Scraping completed successfully![/green]")

                # Create results table
                table = Table(title="Scraping Results")
                table.add_column("Property", style="cyan")
                table.add_column("Value", style="green")

                table.add_row("Novel Title", result["novel_title"])
                table.add_row("Author", result["author"])
                table.add_row("Total Chapters", str(result["total_chapters"]))
                table.add_row("Successful Chapters", str(result["successful_chapters"]))
                table.add_row("Failed Chapters", str(result["failed_chapters"]))
                table.add_row("Processing Time", f"{result['processing_time']:.1f}s")
                table.add_row("Output Directory", result["output_directory"])

                if result.get("generated_files"):
                    files_text = "\n".join(
                        Path(f).name for f in result["generated_files"]
                    )
                    table.add_row("Generated Files", files_text)

                console.print(table)

                # Display statistics
                if result.get("statistics"):
                    stats = result["statistics"]
                    stats_panel = Panel(
                        f"Total Words: {stats['total_words']:,}\n"
                        f"Average Words per Chapter: {stats['average_words_per_chapter']:,}\n"
                        f"Estimated Reading Time: {stats['estimated_reading_time_hours']:.1f} hours",
                        title="Novel Statistics",
                        border_style="blue",
                    )
                    console.print(stats_panel)
        else:
            console.print(f"[red]❌ Scraping failed: {result['error']}[/red]")
            sys.exit(1)

    except KeyboardInterrupt:
        if progress_display:
            progress_display.stop()
        console.print("\n[yellow]⏹️  Scraping interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        if progress_display:
            progress_display.stop()
        console.print(f"[red]💥 Unexpected error: {e}[/red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


@cli.command("generate-epub")
@click.option(
    "--input",
    "-i",
    "input_file",
    help="Input markdown file path",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--output",
    "-o",
    "output_dir",
    help="Output directory for EPUB file",
    default="./",
    show_default=True,
    type=click.Path(path_type=Path),
)
@click.option(
    "--title",
    "-t",
    help="Novel title (overrides YAML metadata if provided)",
    default=None,
)
@click.option(
    "--author",
    "-a",
    help="Author name (overrides YAML metadata if provided)",
    default=None,
)
@click.option(
    "--description",
    "-d",
    help="Novel description (overrides YAML metadata if provided)",
    default=None,
)
@click.option(
    "--cover",
    "-c",
    help="Cover image path",
    default=None,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--css",
    help="Custom CSS file path",
    default=None,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--no-toc",
    is_flag=True,
    help="Disable table of contents generation",
)
@click.option(
    "--check-duplicates",
    is_flag=True,
    help="Check for and report duplicate content in markdown file",
)
@click.option(
    "--use-ebooklib",
    is_flag=True,
    help="Force use of EbookLib instead of Pandoc for EPUB generation",
)
@click.option(
    "--no-fallback",
    is_flag=True,
    help="Disable automatic fallback to EbookLib when Pandoc fails",
)
@click.option(
    "--silent",
    is_flag=True,
    help="Silent mode - show only progress bar and success message",
)
@click.pass_context
def generate_epub(
    ctx,
    input_file: Path,
    output_dir: Path,
    title: Optional[str],
    author: Optional[str],
    description: Optional[str],
    cover: Optional[Path],
    css: Optional[Path],
    no_toc: bool,
    check_duplicates: bool,
    use_ebooklib: bool,
    no_fallback: bool,
    silent: bool,
) -> None:
    """Generate EPUB from existing markdown file."""
    verbose = ctx.obj.get("verbose", False)
    quiet = ctx.obj.get("quiet", False)
    config_file = ctx.obj.get("config")

    try:
        # Load configuration
        config = get_config(config_file)

        # Override EPUB config with CLI options
        epub_config = config.setdefault("epub", {})
        if no_toc:
            epub_config["include_toc"] = False
        # Note: if no_toc is False, we keep the config file value
        if use_ebooklib:
            epub_config["use_ebooklib"] = True
        if no_fallback:
            epub_config["ebooklib_fallback"] = False

        # Create EPUB generator
        epub_generator = EPUBGenerator(config, silent=silent)

        # Check if we can proceed with EPUB generation
        if (
            not epub_generator.pandoc_available
            and not epub_config.get("use_ebooklib", False)
            and not epub_config.get("ebooklib_fallback", True)
        ):
            console.print(
                "[red]Error: Pandoc is not available and EbookLib fallback is disabled.[/red]"
            )
            console.print(
                "[yellow]Install Pandoc: https://pandoc.org/installing.html[/yellow]"
            )
            console.print(
                "[yellow]Or use --use-ebooklib to force EbookLib usage[/yellow]"
            )
            sys.exit(1)

        # Check for duplicate content if requested
        if check_duplicates:
            duplicate_info = _check_for_duplicates(input_file)
            if duplicate_info["has_duplicates"]:
                console.print("[red]⚠️  DUPLICATE CONTENT DETECTED![/red]")
                console.print(
                    f"[yellow]File size: {duplicate_info['file_size_mb']:.1f}MB[/yellow]"
                )
                console.print(
                    f"[yellow]YAML sections: {duplicate_info['yaml_sections']} (should be 2)[/yellow]"
                )
                console.print(
                    f"[yellow]Title occurrences: {duplicate_info['title_count']}[/yellow]"
                )
                console.print("")
                console.print(
                    "[red]This file appears to contain duplicate content from multiple scraping sessions.[/red]"
                )
                console.print("[yellow]RECOMMENDED SOLUTION:[/yellow]")
                console.print("1. Delete the existing novel directory")
                console.print("2. Re-scrape the novel with a clean start")
                console.print("3. Or manually clean the markdown file")
                console.print("")
                if not click.confirm("Continue with EPUB generation anyway?"):
                    sys.exit(1)

        # Extract YAML metadata from markdown file
        yaml_metadata = _extract_yaml_metadata(input_file)

        # Determine final metadata (CLI options override YAML)
        final_title = (
            title
            or yaml_metadata.get("title")
            or _extract_title_from_markdown(input_file)
        )
        if not final_title:
            final_title = input_file.stem.replace("_", " ").replace("-", " ").title()

        final_author = author or yaml_metadata.get("author")
        final_description = description or yaml_metadata.get("description")
        final_cover = (
            cover or yaml_metadata.get("cover-image") or yaml_metadata.get("cover_path")
        )

        # Prepare metadata for EPUB generation
        metadata = {"title": final_title}
        if final_author:
            metadata["author"] = final_author
        if final_description:
            metadata["description"] = final_description
        if final_cover:
            # Handle both absolute and relative cover paths
            cover_path = Path(final_cover)
            if not cover_path.is_absolute():
                # Resolve relative to markdown file directory
                cover_path = input_file.parent / cover_path
            if cover_path.exists():
                metadata["cover_path"] = str(cover_path)
            else:
                if not quiet:
                    console.print(
                        f"[yellow]Warning: Cover image not found: {cover_path}[/yellow]"
                    )

        # Add any additional YAML metadata
        for key, value in yaml_metadata.items():
            if (
                key
                not in ["title", "author", "description", "cover-image", "cover_path"]
                and value
            ):
                metadata[key] = value

        # Create output directory
        output_dir.mkdir(parents=True, exist_ok=True)

        if not quiet and not silent:
            console.print(f"[blue]Generating EPUB from:[/blue] {input_file}")
            console.print(f"[blue]Title:[/blue] {final_title}")
            if final_author:
                console.print(f"[blue]Author:[/blue] {final_author}")
            if final_description:
                console.print(
                    f"[blue]Description:[/blue] {final_description[:100]}{'...' if len(final_description) > 100 else ''}"
                )
            console.print(f"[blue]Output directory:[/blue] {output_dir}")
            if css:
                console.print(f"[blue]Using CSS:[/blue] {css}")
            elif yaml_metadata.get("epub-css"):
                console.print(
                    f"[blue]Using CSS from YAML:[/blue] {yaml_metadata.get('epub-css')}"
                )
            if metadata.get("cover_path"):
                console.print(f"[blue]Cover image:[/blue] {metadata.get('cover_path')}")

        # Generate EPUB
        result = epub_generator.generate_epub(
            str(input_file),
            output_dir,
            final_title,
            css_file=str(css) if css else None,
            metadata=metadata,
        )

        if result:
            epub_path = output_dir / result
            if not quiet and not silent:
                console.print(
                    f"[green]✅ EPUB generated successfully:[/green] {epub_path}"
                )
                console.print(
                    f"[green]File size:[/green] {epub_path.stat().st_size:,} bytes"
                )
        else:
            if not silent:
                console.print("[red]❌ Failed to generate EPUB[/red]")
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error generating EPUB: {e}[/red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


def _extract_title_from_markdown(markdown_file: Path) -> Optional[str]:
    """Extract title from markdown file (first H1 heading)."""
    try:
        with open(markdown_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Skip YAML frontmatter if present
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                content = parts[2]

        # Find first H1 heading
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("# "):
                return line[2:].strip()
            # Stop after first few lines to avoid reading entire file
            if len(line) > 0 and not line.startswith("#"):
                break
    except Exception:
        pass
    return None


def _extract_yaml_metadata(markdown_file: Path) -> Dict[str, Any]:
    """Extract YAML frontmatter metadata from markdown file."""
    try:
        with open(markdown_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Check if file starts with YAML frontmatter
        if not content.startswith("---"):
            return {}

        # Split content to extract YAML
        parts = content.split("---", 2)
        if len(parts) < 3:
            return {}

        yaml_content = parts[1].strip()
        if not yaml_content:
            return {}

        # Parse YAML
        metadata = yaml.safe_load(yaml_content)
        return metadata if isinstance(metadata, dict) else {}

    except Exception as e:
        # Log error but don't fail the entire operation
        logger.debug(f"Failed to extract YAML metadata from {markdown_file}: {e}")
        return {}


def _check_for_duplicates(markdown_file: Path) -> Dict[str, Any]:
    """
    Check for duplicate content in markdown file.

    Args:
        markdown_file: Path to markdown file to check

    Returns:
        Dictionary with duplicate detection results
    """
    try:
        file_size_mb = markdown_file.stat().st_size / (1024 * 1024)

        with open(markdown_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Count YAML delimiters (should be exactly 2: opening and closing)
        yaml_sections = content.count("---")

        # Extract title from YAML to count occurrences
        title = None
        yaml_metadata = _extract_yaml_metadata(markdown_file)
        if yaml_metadata and "title" in yaml_metadata:
            title = yaml_metadata["title"]
            title_count = content.count(title) if title else 0
        else:
            title_count = 0

        # Determine if duplicates exist
        has_duplicates = (
            yaml_sections > 2  # More than one YAML frontmatter
            or (title and title_count > 10)  # Title appears too many times
            or file_size_mb > 30  # Suspiciously large file
        )

        return {
            "has_duplicates": has_duplicates,
            "file_size_mb": file_size_mb,
            "yaml_sections": yaml_sections,
            "title_count": title_count,
            "title": title,
        }

    except Exception as e:
        logger.debug(f"Failed to check for duplicates in {markdown_file}: {e}")
        return {
            "has_duplicates": False,
            "file_size_mb": 0,
            "yaml_sections": 0,
            "title_count": 0,
            "title": None,
        }


@cli.command()
def providers():
    """List supported providers and domains."""
    console.print("[bold blue]Supported Providers[/bold blue]")

    provider_list = list_providers()
    domain_list = list_supported_domains()

    if provider_list:
        table = Table(title="Available Providers")
        table.add_column("Provider", style="cyan")
        table.add_column("Supported Domains", style="green")

        for provider in provider_list:
            # Get domains for this provider
            provider_domains = [d for d in domain_list if d]  # Filter out empty domains
            table.add_row(
                provider, ", ".join(provider_domains) if provider_domains else "N/A"
            )

        console.print(table)
    else:
        console.print("[yellow]No providers registered[/yellow]")


@cli.command()
@click.option(
    "--check-pandoc",
    is_flag=True,
    help="Check if Pandoc is installed",
)
def info(check_pandoc: bool):
    """Show system information and dependencies."""
    console.print(f"[bold blue]Web Novel Scraper v{__version__}[/bold blue]")

    info_table = Table(title="System Information")
    info_table.add_column("Component", style="cyan")
    info_table.add_column("Status", style="green")

    # Python version
    info_table.add_row(
        "Python Version",
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    )

    # Check Pandoc
    if check_pandoc:
        from wn_dl.core.epub_generator import EPUBGenerator

        epub_gen = EPUBGenerator({})
        pandoc_version = epub_gen.get_pandoc_version()

        if pandoc_version:
            info_table.add_row("Pandoc", f"✅ {pandoc_version}")
        else:
            info_table.add_row("Pandoc", "❌ Not found")

    # Providers
    provider_count = len(list_providers())
    info_table.add_row("Registered Providers", str(provider_count))

    console.print(info_table)


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()

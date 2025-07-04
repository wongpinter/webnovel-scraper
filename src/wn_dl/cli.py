"""
Command Line Interface for Web Novel Scraper.

This module provides the main CLI entry point and argument parsing.
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional

import click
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
from wn_dl.core.models import ScrapingProgress
from wn_dl.core.processor import NovelProcessor
from wn_dl.providers import list_providers, list_supported_domains

console = Console()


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
    "--verbose",
    "-v",
    is_flag=True,
    help="Enable verbose output",
)
@click.option(
    "--quiet",
    "-q",
    is_flag=True,
    help="Suppress output except errors",
)
@click.option(
    "--config",
    "-c",
    help="Configuration file path",
    default=None,
)
@click.pass_context
def cli(ctx, verbose: bool, quiet: bool, config: Optional[str]):
    """
    Web Novel Scraper - Download and convert web novels to EPUB format.

    A modular scraper that supports multiple web novel providers with
    concurrent processing and high-quality EPUB generation.
    """
    # Ensure context object exists
    ctx.ensure_object(dict)

    # Set up logging with Rich integration
    if quiet and verbose:
        console.print("[red]Error: Cannot use both --quiet and --verbose flags[/red]")
        sys.exit(1)

    setup_rich_logging(console, verbose, quiet)

    # Store configuration in context
    ctx.obj["verbose"] = verbose
    ctx.obj["quiet"] = quiet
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
            result = await processor.process_novel(
                novel_url=url,
                output_dir=output,
                formats=formats,
                progress_callback=progress_callback,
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

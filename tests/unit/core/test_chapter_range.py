"""Tests for downloading a range of chapters (no network access)."""

from unittest.mock import AsyncMock, patch

import pytest
from bs4 import BeautifulSoup
from click.testing import CliRunner

from wn_dl.cli import cli
from wn_dl.config import get_config, get_provider_config
from wn_dl.core.chapter_range import select_chapter_range
from wn_dl.core.models import ChapterData, NovelMetadata
from wn_dl.core.processor import NovelProcessor
from wn_dl.providers import NovelFullScraper


def chapters(*numbers):
    return [{"number": n, "url": f"https://example.com/chapter-{n}"} for n in numbers]


def numbers_of(selected):
    return [int(c["number"]) for c in selected]


def test_selects_by_number_not_position():
    selected, warnings = select_chapter_range(chapters(1, 2, 4, 5, 6), 4, 5)
    assert numbers_of(selected) == [4, 5]
    assert warnings == []


def test_open_ended_ranges():
    chapter_list = chapters(1, 2, 3, 4)
    assert numbers_of(select_chapter_range(chapter_list, start=3)[0]) == [3, 4]
    assert numbers_of(select_chapter_range(chapter_list, end=2)[0]) == [1, 2]


def test_accepts_string_numbers():
    assert numbers_of(select_chapter_range(chapters("1", "2", "10"), 2, 10)[0]) == [
        2,
        10,
    ]


def test_warns_about_gaps_repeats_and_unnumbered():
    selected, warnings = select_chapter_range(chapters(1, 2, 2, None, 5), 1, 6)
    assert numbers_of(selected) == [1, 2, 2, 5]
    text = "\n".join(warnings)
    assert "3 chapter number(s)" in text and "3, 4, 6" in text
    assert "more than once" in text
    assert "without a chapter number" in text


@pytest.mark.parametrize(
    "chapter_list, start, end",
    [
        (chapters(1, 2), 3, 4),
        (chapters(1, 2), 2, 1),
        (chapters(1, 2), 0, 1),
        (chapters(None), 1, 2),
    ],
)
def test_rejects_unusable_ranges(chapter_list, start, end):
    with pytest.raises(ValueError):
        select_chapter_range(chapter_list, start, end)


@pytest.fixture
def scraper():
    return NovelFullScraper(get_provider_config("novelfull"))


@pytest.mark.parametrize(
    "path",
    ["novel/chapter-404.html", "novel/chapter-4040.html", "novel/chapter-7-missing.html"],
)
def test_real_chapters_are_not_mistaken_for_error_pages(scraper, path):
    assert scraper._is_valid_chapter_url(f"https://novelfull.com/{path}")


@pytest.mark.parametrize("path", ["404", "404.html", "error", "page-not-found/"])
def test_error_pages_are_rejected(scraper, path):
    assert not scraper._is_valid_chapter_url(f"https://novelfull.com/{path}")


def test_novelfull_page_count_from_last_link(scraper):
    soup = BeautifulSoup(
        '<ul class="pagination"><li><a href="/n.html?page=7">7</a></li>'
        '<li class="last"><a href="/n.html?page=147">Last</a></li></ul>',
        "lxml",
    )
    assert scraper._get_total_pages(soup) == 147


class FakeScraper:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def get_novel_metadata(self, url):
        return NovelMetadata(
            title="Test Novel", author="Author", description="", source_url=url
        )

    async def get_chapter_list(self, url):
        return chapters(*range(1, 11))

    async def scrape_chapter_content(self, url):
        number = int(url.rsplit("-", 1)[-1])
        return ChapterData(
            title=f"Chapter {number}",
            content=f"Text of chapter {number}.",
            url=url,
            chapter_number=number,
        )


@pytest.fixture
def fake_site(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    # Font validation is unrelated here, and other tests leave its global state
    # mocked, so stub it to keep these tests independent of run order
    with patch.object(
        NovelProcessor, "_get_scraper", AsyncMock(return_value=FakeScraper())
    ), patch(
        "wn_dl.core.font_manager.validate_font_selection", return_value=(True, "")
    ):
        yield tmp_path / "out"


async def test_processor_downloads_only_range_and_skips_database(fake_site):
    processor = NovelProcessor(get_config())
    with patch.object(processor, "db_service") as db_service:
        result = await processor.process_novel_enhanced(
            "https://example.com/novel",
            output_dir=str(fake_site),
            formats=["markdown"],
            save_individual_chapters=False,
            start_chapter=3,
            end_chapter=5,
        )
    assert result["success"], result
    assert result["total_chapters"] == result["successful_chapters"] == 3
    assert result["output_directory"].endswith("_ch3-5")
    assert db_service.method_calls == []
    text = open(result["generated_files"][0], encoding="utf-8").read()
    assert "Text of chapter 3." in text and "Text of chapter 5." in text
    assert "Text of chapter 2." not in text and "Text of chapter 6." not in text


@pytest.mark.parametrize(
    "args, stdin",
    [(["--start-chapter", "3", "--end-chapter", "5"], None), (["--ask-range"], "3\n5\n")],
)
@pytest.mark.parametrize("batch", [False, True])
def test_cli_passes_range_through(fake_site, tmp_path, args, stdin, batch):
    url = "https://example.com/novel"
    if batch:
        url_file = tmp_path / "urls.txt"
        url_file.write_text(url + "\n")
        source = ["--files", str(url_file)]
    else:
        source = ["--url", url]
    result = CliRunner().invoke(
        cli,
        ["scrape", *source, "-o", str(fake_site), "-f", "markdown", "--no-cover", *args],
        input=stdin,
    )
    assert result.exit_code == 0, result.output
    assert "3 chapters downloaded" in result.output
    assert [p.name for p in fake_site.iterdir()][0].endswith("_ch3-5")


def test_cli_rejects_reversed_range():
    result = CliRunner().invoke(
        cli, ["scrape", "-u", "x", "--start-chapter", "5", "--end-chapter", "3"]
    )
    assert result.exit_code == 2
    assert "is before start chapter" in result.output

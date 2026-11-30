"""
Provider-independent selection of a range of chapters.
"""

from collections import Counter
from typing import Dict, List, Optional, Tuple


def range_label(start: Optional[int], end: Optional[int]) -> str:
    """Short label for a range, used in output directory names."""
    return f"ch{start or 1}-{end or 'end'}"


def select_chapter_range(
    chapter_list: List[Dict], start: Optional[int] = None, end: Optional[int] = None
) -> Tuple[List[Dict], List[str]]:
    """
    Select the chapters whose chapter number is within [start, end].

    Chapters are matched on the "number" reported by the provider, not on their
    position in the list, because gaps and side stories make the two differ.
    The provider's ordering is preserved.

    Args:
        chapter_list: Chapter dictionaries returned by a provider
        start: First chapter number to include (None for no lower limit)
        end: Last chapter number to include (None for no upper limit)

    Returns:
        Tuple of (selected chapters, warnings to show the user)

    Raises:
        ValueError: If the range is invalid or matches no chapters
    """
    if any(value is not None and value < 1 for value in (start, end)):
        raise ValueError("Chapter numbers must be 1 or greater")
    if start is not None and end is not None and end < start:
        raise ValueError(f"End chapter {end} is before start chapter {start}")

    numbered = []
    unnumbered = 0
    for chapter in chapter_list:
        # Providers report the number as an int, a numeric string or None
        try:
            numbered.append((int(chapter.get("number")), chapter))
        except (TypeError, ValueError):
            unnumbered += 1

    if not numbered:
        raise ValueError(
            "Cannot select a chapter range: this provider reported no chapter numbers"
        )

    first = start if start is not None else 1
    last = end if end is not None else max(number for number, _ in numbered)
    selected = [(n, chapter) for n, chapter in numbered if first <= n <= last]

    if not selected:
        lowest = min(number for number, _ in numbered)
        highest = max(number for number, _ in numbered)
        requested = f"{first}-{end}" if end is not None else f"{first} onwards"
        raise ValueError(
            f"No chapters found in range {requested}. "
            f"Chapter numbers found: {lowest}-{highest}"
        )

    warnings = []
    counts = Counter(number for number, _ in selected)

    missing_count = last - first + 1 - len(counts)
    if missing_count > 0:
        examples = []
        number = first
        while len(examples) < min(missing_count, 10):
            if number not in counts:
                examples.append(str(number))
            number += 1
        more = ", ..." if missing_count > len(examples) else ""
        warnings.append(
            f"{missing_count} chapter number(s) in the requested range were not "
            f"found: {', '.join(examples)}{more}"
        )

    repeated = sorted(number for number, count in counts.items() if count > 1)
    if repeated:
        more = ", ..." if len(repeated) > 10 else ""
        warnings.append(
            "Some chapter numbers appear more than once (for example in side "
            "stories) and all matches are included: "
            f"{', '.join(map(str, repeated[:10]))}{more}"
        )

    if unnumbered:
        warnings.append(
            f"{unnumbered} chapter(s) without a chapter number were left out"
        )

    return [chapter for _, chapter in selected], warnings

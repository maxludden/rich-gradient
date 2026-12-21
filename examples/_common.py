"""Shared helper for the example scripts: save a recorded console as a docs image."""

from __future__ import annotations

import io
from collections.abc import Iterable
from pathlib import Path

from rich.console import Console, ConsoleOptions, RenderResult
from rich.segment import Segment
from rich.style import Style

from rich_gradient.theme import GRADIENT_TERMINAL_THEME

IMG_DIR = Path(__file__).resolve().parents[1] / "docs" / "img"

#: Blank rows above/below and blank columns left/right of the content in every image.
PADDING: tuple[int, int] = (1, 2)

#: Prepended to every SVG so viewers that do not assume UTF-8 decode it correctly.
XML_DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>\n'


def _is_blank_style(style: Style | None) -> bool:
    """Return whether whitespace in ``style`` is invisible on the terminal background.

    Args:
        style: The segment's style.

    Returns:
        True when a space drawn in this style shows nothing.
    """
    if style is None:
        return True
    # An explicit "default" background paints nothing, so only a real color counts.
    painted_bg = style.bgcolor is not None and not style.bgcolor.is_default
    return not (
        painted_bg
        or style.reverse
        or style.underline
        or style.underline2
        or style.overline
        or style.strike
    )


def _leading_blank(line: list[Segment]) -> int:
    """Count the blank cells at the start of ``line``.

    Args:
        line: One line of segments.

    Returns:
        The number of leading cells that show nothing.
    """
    count = 0
    for segment in line:
        if not _is_blank_style(segment.style):
            return count
        stripped = segment.text.lstrip(" ")
        count += len(segment.text) - len(stripped)
        if stripped:
            return count
    return count


def _trailing_blank(line: list[Segment]) -> int:
    """Count the blank cells at the end of ``line``.

    Args:
        line: One line of segments.

    Returns:
        The number of trailing cells that show nothing.
    """
    count = 0
    for segment in reversed(line):
        if not _is_blank_style(segment.style):
            return count
        stripped = segment.text.rstrip(" ")
        count += len(segment.text) - len(stripped)
        if stripped:
            return count
    return count


def _pad_to_content(console: Console) -> tuple[list[list[Segment]], int]:
    """Trim the recorded output to its content and surround it with ``PADDING``.

    Margins the example already printed (blank lines, centering) are removed
    first, so every image ends up with exactly the same gap around its content.

    Args:
        console: A console created with ``record=True``.

    Returns:
        The padded lines and their width in cells.
    """
    with console._record_buffer_lock:
        segments = list(Segment.filter_control(console._record_buffer))
    lines = [list(line) for line in Segment.split_lines(segments)]

    # Content rows are those with at least one visible cell.
    widths = [Segment.get_line_length(line) for line in lines]
    visible = [i for i, line in enumerate(lines) if _leading_blank(line) < widths[i]]
    if not visible:
        lines, widths, visible = [[]], [0], [0]
    lines = lines[visible[0] : visible[-1] + 1]
    widths = widths[visible[0] : visible[-1] + 1]

    content = [
        (line, width)
        for line, width in zip(lines, widths)
        if _leading_blank(line) < width
    ]
    left = min((_leading_blank(line) for line, _ in content), default=0)
    right = max((width - _trailing_blank(line) for line, width in content), default=0)
    content_width = max(right - left, 0)

    pad_y, pad_x = PADDING
    total_width = content_width + 2 * pad_x
    blank_row = [Segment(" " * total_width)]
    side = Segment(" " * pad_x)

    padded: list[list[Segment]] = [blank_row] * pad_y
    for line in lines:
        # Keep the cells between the left and right content edges.
        # divide() stops early once the line runs out, so pad the result.
        parts = list(Segment.divide(line, [left, right])) + [[], []]
        middle = Segment.adjust_line_length(list(parts[1]), content_width)
        padded.append([side, *middle, side])
    padded.extend([blank_row] * pad_y)
    return padded, total_width


class _Lines:
    """A renderable that replays pre-rendered lines of segments."""

    def __init__(self, lines: Iterable[list[Segment]]) -> None:
        """Store the lines to replay.

        Args:
            lines: Lines of segments, without trailing newlines.
        """
        self.lines = list(lines)

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        """Yield each stored line followed by a newline."""
        for line in self.lines:
            yield from line
            yield Segment.line()


def save_svg(console: Console, name: str, unique_id: str | None = None) -> None:
    """Save everything ``console`` recorded to ``docs/img/<name>``.

    The content is cropped to its visible cells and padded by ``PADDING``
    (rows, columns), so no image's content touches the terminal frame.

    Args:
        console: A console created with ``record=True``.
        name: Output path relative to ``docs/img``.
        unique_id: Fixed id for the SVG's CSS classes. Defaults to None, which
            derives one from the content.
    """
    lines, width = _pad_to_content(console)
    padded = Console(
        record=True, width=width, file=io.StringIO(), color_system="truecolor"
    )
    padded.print(_Lines(lines), end="", crop=False, soft_wrap=True)

    path = IMG_DIR / name
    # Source distributions leave out docs/img, so the folder may not exist.
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = padded.export_svg(
        title="rich-gradient",
        theme=GRADIENT_TERMINAL_THEME,
        unique_id=unique_id,
    )
    # Rich omits the XML declaration; without it macOS Quick Look decodes the
    # file as Latin-1 and box-drawing characters render as mojibake.
    path.write_text(XML_DECLARATION + svg, encoding="utf-8")
    print(f"-> saved docs/img/{name}")

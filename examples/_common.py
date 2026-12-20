"""Shared helper for the example scripts: save a recorded console as a docs image."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console

from rich_gradient.theme import GRADIENT_TERMINAL_THEME

IMG_DIR = Path(__file__).resolve().parents[1] / "docs" / "img"


def save_svg(console: Console, name: str, unique_id: str | None = None) -> None:
    """Save everything ``console`` recorded to ``docs/img/<name>``.

    Args:
        console: A console created with ``record=True``.
        name: Output path relative to ``docs/img``.
        unique_id: Fixed id for the SVG's CSS classes. Defaults to None, which
            derives one from the content.
    """
    console.save_svg(
        str(IMG_DIR / name),
        title="rich-gradient",
        theme=GRADIENT_TERMINAL_THEME,
        unique_id=unique_id,
    )
    print(f"-> saved docs/img/{name}")

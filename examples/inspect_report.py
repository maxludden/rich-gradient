"""Render the docs screenshot for the gradient ``inspect``."""

from __future__ import annotations

from dataclasses import dataclass

from _common import save_svg
from rich.console import Console

from rich_gradient import Inspect


@dataclass
class Point:
    """A 2D point."""

    x: int = 1
    y: float = 2.5
    label: str = "origin"


def main() -> None:
    """Print a gradient inspection of a dataclass and save it as an SVG."""
    console = Console(record=True, width=64)
    console.print(Inspect(Point(), colors=["#38bdf8", "#a855f7", "#f97316"]))
    save_svg(console, "inspect.svg")


if __name__ == "__main__":
    main()

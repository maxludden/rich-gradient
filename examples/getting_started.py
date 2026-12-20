"""Render the README's opening image: a short gradient description of the library."""

from __future__ import annotations

from _common import save_svg
from rich.console import Console

from rich_gradient import Gradient, GradientTheme, Text


def main() -> None:
    """Print the library description with a gradient and save it."""
    console = Console(record=True, width=64, theme=GradientTheme())
    console.line()
    console.print(
        Gradient(
            Text(
                "rich-gradient is a package that extends the great rich library with \
    gradient text, panels, rules, and spectrum utilities.",
                justify="center",
            ),
            highlight_words={"rich-gradient": "bold #ddd", "rich": "bold #ddd"},
        ),
        justify="center",
    )
    console.line()
    save_svg(console, "getting_started.svg")


if __name__ == "__main__":
    main()

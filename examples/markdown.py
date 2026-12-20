"""Print Markdown with a gradient inside a plain Rich panel."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel

from rich_gradient import Markdown

MARKDOWN = """# Gradient Markdown

Supports markdown just as rich does. However like other rich-gradient renderables, \
it allows for gradient coloring of text.

## Colors:
- #0ff
- #f0f
- #ff0
"""


def main() -> None:
    """Print the Markdown sample."""
    Console(width=88).print(
        Panel(Markdown(MARKDOWN, colors=["#0ff", "#f0f", "#ff0"]), padding=(1, 2))
    )


if __name__ == "__main__":
    main()

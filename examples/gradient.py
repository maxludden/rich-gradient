"""Render gradients around arbitrary Rich renderables for the documentation."""

from __future__ import annotations

from _common import save_svg
from rich.console import Console
from rich.markdown import Markdown

from rich_gradient.panel import Panel


def render_panel_example() -> None:
    """Render a panel example with gradient text and background."""
    console = Console(record=True, width=80)
    markdown = Markdown(
        """
# Gradient Panels

- **Wrap any renderable**: tables, markdown, syntax.
- **Highlight** sections with *highlight_words* or regex.
- Combine with **Rich's layout** primitives.

""".strip()
    )
    gradient_panel = Panel(
        markdown,
        colors=["#38bdf8", "#a855f7", "#f97316"],
        bg_colors=["#000000"],
        justify="center",
        highlight_words={"Gradient Panels": "#ffffff"},
        # Regexes run on the rendered plain text, where Markdown has already
        # consumed the ``**``/``*`` markers, so match the emphasized phrases.
        highlight_regex={
            r"Wrap any renderable|\bHighlight\b|Rich's layout": "bold #ddffdd",
            r"\bhighlight_words\b": "italic #ddccff",
        },
        padding=(1, 2),
    )
    console.print(gradient_panel, justify="center")
    save_svg(console, "gradient-panel.svg")


def main() -> None:
    """Render gradient examples for the documentation."""
    render_panel_example()


if __name__ == "__main__":
    main()

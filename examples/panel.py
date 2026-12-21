"""Show how `rich_gradient.Panel` enhances Rich panels with gradient styling."""

from __future__ import annotations

from _common import save_svg
from rich.console import Console
from rich.panel import Panel as RichPanel

from rich_gradient import Panel, Text


def main() -> None:
    """Demonstrate the features of `rich_gradient.Panel` with a gradient-styled panel."""
    console = Console(record=True, width=88)
    inner = RichPanel.fit(
        Text(
            "Gradient titles, custom borders, and highlighted keywords.",
            style="bold",
        ),
        title="[b]Features[/b]",
        padding=(1, 2),
    )

    gradient_panel = Panel(
        inner,
        colors=["#38bdf8", "#a855f7", "#f97316"],
        bg_colors=["#0f172a", "#2c1067"],
        title="rich_gradient.Panel",
        subtitle="powered by Rich",
        border_style="bold",
        highlight_words=[(["Gradient", "title"], "bold white on black", False)],
    )
    console.print(gradient_panel, justify="center")
    save_svg(console, "panel-overview.svg")
    border_only_example()


def border_only_example() -> None:
    """Show `border_only=True`: a gradient border around content Rich styles normally."""
    console = Console(record=True, width=64)
    console.print(
        Panel(
            "[bold cyan]Deploy finished[/] in [green]42s[/]\n"
            "[dim]3 services updated, 0 errors[/]",
            colors=["#38bdf8", "#a855f7", "#f97316"],
            title="border_only=True",
            border_only=True,
            expand=False,
            padding=(1, 2),
            highlight_regex={"border_only": "b i #ffd", "True": "b u #0f0"},
        )
    )
    save_svg(console, "panel-border-only.svg")


if __name__ == "__main__":
    main()

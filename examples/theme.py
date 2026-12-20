"""Print the table of styles that ``GradientTheme`` applies to a console."""

from __future__ import annotations

from rich.console import Console

from rich_gradient import GradientTheme


def main() -> None:
    """Print every default style, marking the ones that differ from Rich's."""
    theme = GradientTheme()
    Console(theme=theme).print(theme, justify="center")


if __name__ == "__main__":
    main()

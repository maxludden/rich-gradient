"""Print "Hello World!" with a random gradient, beside the code that does it."""

from __future__ import annotations

from _common import save_svg
from rich.console import Console, Group
from rich.syntax import Syntax

from rich_gradient import GradientTheme, Text

CODE = """>>> from rich.console import Console
>>> from rich_gradient import Text

>>> console = Console()
>>> console.print(Text("[i]Hello[/i] [b u]World[/b u]!"))
"""


def main() -> None:
    """Print the snippet and its output, then save them."""
    console = Console(record=True, width=64, theme=GradientTheme())
    console.line()
    console.print(
        Group(
            Syntax(CODE, "python", background_color="#000", padding=(1, 2)),
            Text("\t[i]Hello[/i] [b u]World[/b u]!"),
        )
    )
    console.line()
    save_svg(console, "hello_world.svg")


if __name__ == "__main__":
    main()

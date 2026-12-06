"""Tests for gradient convenience wrappers around Rich renderables."""

from __future__ import annotations

from collections.abc import Iterable

from rich.columns import Columns as RichColumns
from rich.console import Console, RenderableType
from rich.pretty import Pretty as RichPretty
from rich.segment import Segment
from rich.syntax import Syntax as RichSyntax
from rich.table import Table as RichTable
from rich.tree import Tree as RichTree

from rich_gradient import Columns, Pretty, Syntax, Table, Tree


def _segments(renderable: RenderableType) -> list[Segment]:
    """Render a rich object and return only output segments."""
    console = Console(width=80)
    rendered = console.render(renderable, console.options)
    return [segment for segment in rendered if isinstance(segment, Segment)]


def _has_gradient_style(renderable: RenderableType) -> bool:
    """Return whether rendered output contains a gradient-applied style."""
    return any(
        segment.text.strip()
        and segment.style is not None
        and (segment.style.color is not None or segment.style.bgcolor is not None)
        for segment in _segments(renderable)
    )


def test_table_constructs_forwards_and_renders_gradient() -> None:
    """Table should wrap RichTable and forward row/column mutation methods."""
    table = Table("Name", title="Services", colors=["#ff0000", "#0000ff"])
    table.add_column("Status", justify="center")
    table.add_row("api", "ok")

    assert isinstance(table.table, RichTable)
    assert len(table.table.columns) == 2
    assert _has_gradient_style(table)


def test_tree_constructs_forwards_and_renders_gradient() -> None:
    """Tree should wrap RichTree and forward add() for nested nodes."""
    tree = Tree("Project", colors=["#ff0000", "#0000ff"])
    child = tree.add("src")
    child.add("rich_gradient")

    assert isinstance(tree.tree, RichTree)
    assert isinstance(child, RichTree)
    assert _has_gradient_style(tree)


def test_columns_constructs_and_renders_gradient() -> None:
    """Columns should wrap RichColumns from an iterable of renderables."""
    columns = Columns(
        ["alpha", "beta", "gamma"],
        colors=["#ff0000", "#0000ff"],
        equal=True,
    )

    assert isinstance(columns.columns, RichColumns)
    assert _has_gradient_style(columns)


def test_pretty_constructs_and_renders_gradient() -> None:
    """Pretty should wrap RichPretty for Python objects."""
    pretty = Pretty({"service": "api", "ok": True}, colors=["#ff0000", "#0000ff"])

    assert isinstance(pretty.pretty, RichPretty)
    assert _has_gradient_style(pretty)


def test_syntax_constructs_and_renders_gradient() -> None:
    """Syntax should wrap RichSyntax for highlighted code."""
    syntax = Syntax(
        "print('hello')",
        "python",
        colors=["#ff0000", "#0000ff"],
        line_numbers=True,
    )

    assert isinstance(syntax.syntax, RichSyntax)
    assert _has_gradient_style(syntax)


def test_package_exports_custom_renderables() -> None:
    """Package root should export the custom renderable wrappers."""
    exported: Iterable[type[object]] = (Table, Tree, Columns, Pretty, Syntax)
    assert all(wrapper.__module__.startswith("rich_gradient.") for wrapper in exported)


def _segment_colors(renderable: object, width: int = 40) -> set[str]:
    """Render with truecolor and return the foreground colors used."""
    import io

    from rich.console import Console

    console = Console(
        width=width, force_terminal=True, color_system="truecolor", file=io.StringIO()
    )
    return {
        seg.style.color.name
        for seg in console.render(renderable)
        if seg.style and seg.style.color and seg.text.strip()
    }


def test_syntax_keeps_token_colors_by_default() -> None:
    """Highlighted tokens keep the theme color while plain code gets the gradient."""
    code = 'x = "a"'
    kept = _segment_colors(Syntax(code, "python", colors=["#ff0000", "#0000ff"]))
    flat = _segment_colors(
        Syntax(code, "python", colors=["#ff0000", "#0000ff"], keep_token_colors=False)
    )
    assert "#e6db74" in kept  # monokai string color survives
    assert "#e6db74" not in flat


def test_expanded_panel_fills_width() -> None:
    """An expanding Panel spans the console so the border shares the ramp."""
    import io

    from rich.console import Console

    from rich_gradient import Panel

    console = Console(width=30, file=io.StringIO(), record=True)
    console.print(Panel("hi", colors=["red", "blue"], expand=True))
    assert all(len(line.rstrip()) == 30 for line in console.export_text().splitlines())

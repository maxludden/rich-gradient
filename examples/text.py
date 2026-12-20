"""Render every ``rich_gradient.Text`` image used in the README and docs."""

from __future__ import annotations

from _common import save_svg
from rich.console import Console, Group, JustifyMethod, RenderableType
from rich.panel import Panel

from rich_gradient import Spectrum, Text

COLOR_FORMATS = """If you like to specify your own \
colors, you can specify a list of colors. Colors can be specified \
as:

    - 3 and 6 digit hex strings:
        - '#ff0000'
        - '#9F0'
    - RGB tuples or strings:
        - (255, 0, 0)
        - 'rgb(95, 0, 255)'
    - CSS3 Color names:
        - 'tomato'
        - 'springgreen'
        - 'dodgerblue'
    - rich.color.Color names:
        - 'grey62'
        - 'purple4'
    - rich.color.Color objects

Just make sure to pass at least two colors... otherwise the gradient \
is superfluous!\n\nThis gradient uses:

    - 'magenta'
    - 'gold1'
    - '#0f0'"""


def quickstart() -> RenderableType:
    """Docs: install panel and a first gradient."""
    return Group(
        Panel(
            Text("uv add rich-gradient", style="bold green"),
            title=Text("Install", colors=["#22d3ee", "#a855f7"], style="bold"),
            padding=(1, 2),
            width=44,
        ),
        Text(
            "Rich gradients with almost no setup.",
            colors=["#38bdf8", "#a855f7", "#f97316"],
            style="bold",
            justify="center",
        ),
    )


def palettes() -> RenderableType:
    """Docs: three ways to choose colors."""
    return Group(
        Text(
            "Explicit color stops",
            colors=["#0ea5e9", "#a855f7", "#f97316"],
            style="bold",
        ),
        Text("Auto-generated hues (hues=6)", colors=None, hues=6, style="italic"),
        Text(
            "Palette via Spectrum(seed=7)",
            colors=Spectrum(hues=5, seed=7).triplets,
            style="underline",
        ),
    )


def backgrounds() -> RenderableType:
    """Docs: foreground and background gradients."""
    return Group(
        Text(
            "Matching foreground/background stops",
            colors=["#2563eb", "#ec4899"],
            bg_colors=["#0f172a", "#1f2937"],
            style="bold",
        ),
        Text(
            "Foreground rainbow with solid background",
            rainbow=True,
            bg_colors=["#111827"],
            style="bold italic",
        ),
        Text(
            "Background-only gradient",
            colors=["#f1f5f9"],
            bg_colors=["#22d3ee", "#a855f7", "#f97316"],
            style="bold black",
        ),
    )


def two_colors() -> RenderableType:
    """README: "Two Color Gradient"."""
    return Text("This a gradient with two colors.", colors=["#f00", "orange"])


def four_colors() -> RenderableType:
    """README: "Specific Four-Color Gradient Example"."""
    return Text(
        "This a gradient uses four specific colors.",
        colors=["#f00", "#ff9900", "#ff0", "Lime"],
        justify="center",
    )


def rainbow() -> RenderableType:
    """README: "Rainbow Gradient Example"."""
    return Text("This is a rainbow gradient.", rainbow=True, justify="center")


def still_rich_text() -> RenderableType:
    """README: "Still inherits from rich.text.Text"."""
    return Group(
        Text(
            "This is an underlined rainbow gradient.",
            rainbow=True,
            style="underline",
            justify="center",
        ),
        "",
        Text("This is a bold italic gradient.", style="bold italic", justify="center"),
    )


def color_formats() -> None:
    """README: every accepted color format, each highlighted in its own color."""
    text = Text(COLOR_FORMATS, colors=["magenta", "gold1", "#0f0"])
    text.highlight_regex(r"magenta", "#ff00ff")
    text.highlight_regex(r"#9F0", "#99fF00")
    text.highlight_words(["gold1"], style="gold1")
    text.highlight_regex(r"springgreen", style="#00FF7F")
    text.highlight_regex(r"dodgerblue", style="#1E90FF")
    text.highlight_regex(r"grey62", style="grey62")
    text.highlight_regex(r"purple4", style="purple4")
    text.highlight_regex(r"#f09", style="#f09")
    text.highlight_regex(r"#ff0000|\(255, 0, 0\)", style="#f00")
    text.highlight_regex(r"tomato", style="#ff6347")
    text.highlight_regex(r"#00FFFF", style="#00FFFF")
    text.highlight_regex(
        r"rich_gradient\.color\.Color|rich_gradient\.style\.Style|rich\.color\.Color|'|white",
        style="italic white",
    )
    console = Console(record=True, width=64)
    console.print(
        Panel(
            text,
            title=Text("Color Formats", style="bold"),
            padding=(1, 4),
            width=64,
        )
    )
    save_svg(
        console, "v0.3.4/gradient_text_custom_colors.svg", unique_id="text_example_4"
    )


def save(
    renderable: RenderableType,
    name: str,
    width: int = 64,
    justify: JustifyMethod | None = "center",
) -> None:
    """Print ``renderable`` between blank lines and save it.

    Args:
        renderable: The example to print.
        name: Output filename under ``docs/img``.
        width: Console width in cells. Defaults to 64.
        justify: Alignment passed to ``console.print``. Defaults to ``"center"``.
    """
    console = Console(record=True, width=width)
    console.line()
    console.print(renderable, justify=justify)
    console.line()
    save_svg(console, name)


def main() -> None:
    """Write every ``Text`` image."""
    save(quickstart(), "text-quickstart.svg", width=72)
    save(palettes(), "text-palettes.svg", width=76)
    save(backgrounds(), "text-backgrounds.svg", width=76)
    save(two_colors(), "two_color_gradient.svg")
    save(four_colors(), "text-four-colors.svg", justify=None)
    save(rainbow(), "text-rainbow.svg", justify=None)
    save(still_rich_text(), "text-still-rich-text.svg")
    color_formats()


if __name__ == "__main__":
    main()

"""A Rich ``Text`` subclass with per-character gradient colors.

This module provides a Rich-compatible Text subclass that adds per-character
gradient coloring and optional background-color gradients on top of the
rich.text.Text functionality. It preserves all of rich.text.Text's features
(spans, markup parsing, justification, overflow handling, highlighting, etc.)
while enabling smooth multi-stop gradients, rainbow generation, and single-color
optimizations.
"""

from collections.abc import Iterable, Sequence
from typing import TypeAlias

from rich.color import Color, ColorParseError
from rich.color_triplet import ColorTriplet
from rich.console import Console, ConsoleOptions, JustifyMethod, OverflowMethod
from rich.control import strip_control_codes
from rich.panel import Panel
from rich.segment import Segment
from rich.style import Style, StyleType
from rich.text import Span, TextType
from rich.text import Text as RichText

from rich_gradient._color_ext import parse_color
from rich_gradient.spectrum import Spectrum, validate_hues
from rich_gradient.theme import GRADIENT_TERMINAL_THEME

ColorType: TypeAlias = str | Color | ColorTriplet | tuple[int, int, int]


class Text(RichText):
    """A drop-in ``rich.text.Text`` with gradient colors baked into its spans.

    Unlike ``Gradient``, which recolors a renderable at render time, ``Text``
    stores one color span per character, so it can be measured, sliced, and
    appended like any other Rich ``Text``.

    Args:
        text (TextType): The text: a string (parsed as console markup when ``markup`` is
            True) or a Rich ``Text``, e.g. ``"[bold]Hello[/bold], world"``. Defaults to
            ``""``.
        colors (Optional[Sequence[ColorType]]): Foreground color stops. Each stop may be
            a color name (Rich/ANSI names such as ``"red"`` keep Rich's meaning; CSS
            names such as ``"tomato"`` also work), a hex string (``"#f00"``,
            ``"#ff0000"``), an ``"rgb(255, 0, 0)"`` string, an ``(r, g, b)`` tuple, or a
            ``rich.color.Color``, e.g. ``["#f00", "orange", (0, 128, 255)]``. If omitted
            and ``rainbow`` is False, ``hues`` colors are taken from the spectrum
            palette. Defaults to None.
        hues (int): Number of colors to take from the spectrum palette when ``colors``
            is omitted (a run of consecutive hues with a random starting point). Valid
            values are 2 to 17. Defaults to 5.
        rainbow (bool): Use the full 17-color spectrum palette, ignoring ``colors`` and
            ``hues``. Defaults to False.
        style (StyleType): Base style applied under the gradient. A style string or
            ``rich.style.Style``, e.g. ``"dim italic"``. Any color in this style is
            replaced by the gradient. Defaults to ``""``.
        justify (JustifyMethod): Text justification: ``"default"``, ``"left"``,
            ``"center"``, ``"right"``, or ``"full"``. Defaults to ``"default"``.
        overflow (OverflowMethod): How to handle words too long for a line: ``"fold"``,
            ``"crop"``, ``"ellipsis"``, or ``"ignore"``. Defaults to ``"fold"``.
        no_wrap (bool): Disable wrapping. Defaults to False.
        end (str): String appended after the text when printed. Defaults to a newline.
        tab_size (int): Spaces per tab character. Defaults to 4.
        bg_colors (Optional[Sequence[ColorType]]): Background color stops, in the same
            formats as ``colors``, e.g. ``["#000033", "#330033"]``. If omitted, no
            background gradient is applied. Defaults to None.
        markup (bool): Parse Rich console markup in string input. Defaults to True.
        spans (Optional[Sequence[Span]]): Extra ``rich.text.Span`` objects applied on
            top of the gradient, e.g. ``[Span(0, 5, "underline")]``. Defaults to None.

    Examples:
        >>> from rich.console import Console
        >>> Console().print(Text("Hello, gradient!", colors=["#f00", "#00f"]))
        >>> Console().print(Text("[bold]Rainbow[/bold]", rainbow=True))
    """

    def __init__(
        self,
        text: TextType = "",
        colors: Sequence[ColorType] | None = None,
        hues: int = 5,
        rainbow: bool = False,
        style: StyleType = "",
        justify: JustifyMethod = "default",
        overflow: OverflowMethod = "fold",
        no_wrap: bool = False,
        end: str = "\n",
        tab_size: int = 4,
        bg_colors: Sequence[ColorType] | None = None,
        markup: bool = True,
        spans: Sequence[Span] | None = None,
    ):
        """Initialize the gradient text; see the class docstring for arguments.

        Raises:
            ValueError: If ``hues`` is out of range.
            ColorParseError: If a color string cannot be parsed.
        """
        # Parse the input text with or without markup
        if markup:
            parsed_text = RichText.from_markup(
                text=str(text), style=style, justify=justify, overflow=overflow
            )
        else:
            parsed_text = RichText(
                strip_control_codes(str(text)),
                style=style,
                justify=justify,
                overflow=overflow,
            )

        # Extract parsed attributes
        plain = parsed_text.plain
        parsed_justify = parsed_text.justify
        parsed_overflow = parsed_text.overflow
        parsed_spans = parsed_text._spans

        # Initialize the parent class
        super().__init__(
            plain,
            style=style,
            justify=parsed_justify,
            overflow=parsed_overflow,
            no_wrap=no_wrap,
            end=end,
            tab_size=tab_size,
            spans=parsed_spans,
        )
        validate_hues(hues)
        self._interpolate_bg_colors = False  # Ensure flag is always initialized
        # Normalize color inputs into rich.color.Color instances
        self.colors = self.parse_colors(colors, hues, rainbow)
        self.bg_colors = self.parse_bg_colors(bg_colors)

        # Handle the single-color and single-background case: apply style directly and return early
        if len(self.colors) == 1 and len(self.bg_colors) == 1:
            # Apply the single color style directly, honoring a missing style definition.
            if isinstance(style, Style):
                base_style = style
            elif isinstance(style, str) and style:
                base_style = Style.parse(style)
            else:
                base_style = Style.null()
            color_layer = Style(color=self.colors[0], bgcolor=self.bg_colors[0])
            style_with_color = color_layer + base_style
            for index in range(len(self.plain)):
                self.stylize(style_with_color, index, index + 1)
            return

        # Apply the gradient coloring
        self.apply_gradient()

    @property
    def colors(self) -> list[Color]:
        """The foreground color stops of the gradient."""
        return list(self._colors) if self._colors else []

    @colors.setter
    def colors(self, value: Sequence[Color] | None) -> None:
        """Set the foreground color stops.

        Args:
            value: Parsed ``rich.color.Color`` stops, or ``None`` to clear them.
        """
        self._colors = list(value) if value else []

    @property
    def bg_colors(self) -> list[Color]:
        """The background colors, one per character after interpolation."""
        return list(self._bg_colors) if self._bg_colors else []

    @bg_colors.setter
    def bg_colors(self, value: Sequence[Color] | None) -> None:
        """Set the background colors.

        Args:
            value: Parsed ``rich.color.Color`` values, or ``None`` to clear them.
        """
        self._bg_colors = list(value) if value else []

    @staticmethod
    def _normalize_color(value: ColorType) -> Color:
        """Normalize a single color-like value to a rich.color.Color.

        Accepts: Color, ColorTriplet, 3-tuple of ints, or string parsable
        by Rich's color parser, falling back to rich-color-ext (CSS names and
        3-digit hex) when Rich rejects it.

        Args:
            value (ColorType): The color-like value to normalize.

        Returns:
            Color: The normalized Color instance.

        Raises:
            ColorParseError: If the color value cannot be parsed.
            TypeError: If ``value`` has an unsupported type.
        """
        try:
            if isinstance(value, Color):
                return value
            elif isinstance(value, ColorTriplet):
                return Color.from_rgb(value.red, value.green, value.blue)
            elif isinstance(value, tuple) and len(value) == 3:
                r, g, b = value
                return Color.from_rgb(int(r), int(g), int(b))
            elif isinstance(value, str):
                return parse_color(value)
            else:
                # Reject unsupported types explicitly (e.g., int, None)
                raise TypeError(f"Unsupported color type: {type(value)!r}")
        except ColorParseError as cpe:
            raise ColorParseError(
                f"Failed to parse and normalize color: {value}"
            ) from cpe

    @staticmethod
    def parse_colors(
        colors: Sequence[ColorType] | None = None,
        hues: int = 5,
        rainbow: bool = False,
    ) -> list[Color]:
        """Parse and return a list of colors for the gradient.

        Supports:

        - rgb strings (e.g. ``'rgb(255, 0, 0)'``)
        - rgb tuples (e.g. ``(255, 0, 0)``)
        - 3-digit hex colors (e.g. ``'#f00'``, ``'#F90'``)
        - 6-digit hex colors (e.g. ``'#ff0000'``, ``'#00FF00'``)
        - color names (e.g. ``'tomato'``, ``'aliceblue'``; Rich/ANSI names keep Rich's meaning)
        - ``rich.color.Color`` objects (e.g. ``Color.parse('#FF0000')``)

        Args:
            colors (Optional[Sequence[ColorType]]): Color stops in any of the formats
                above, e.g. ``["#f00", "orange", (0, 128, 255)]``. Defaults to None,
                which takes ``hues`` colors from the spectrum palette.
            hues (int): Number of spectrum colors to use when ``colors`` is omitted.
                Valid values are 2 to 17. Defaults to 5.
            rainbow (bool): Use the full 17-color spectrum, overriding ``colors`` and
                ``hues``. Defaults to False.

        Returns:
            list[rich.color.Color]: The parsed color stops.

        Raises:
            ColorParseError: If any color value cannot be parsed.
            ValueError: If ``hues`` is out of range.
        """
        # When rainbow is True, we use a full 17-color spectrum
        if rainbow:
            return Spectrum(hues=17).colors

        # If no colors are provided, fall back to Spectrum with the specified hues
        if colors is None or len(colors) == 0:
            return Spectrum(validate_hues(hues)).colors

        # If we have colors, parse and normalize them
        parsed: list[Color] = []
        for c in colors:
            try:
                parsed.append(Text._normalize_color(c))
            except Exception as exc:  # pragma: no cover - defensive
                raise ColorParseError(f"Unsupported color value: {c}") from exc
        return parsed

    def parse_bg_colors(
        self, bg_colors: Sequence[ColorType] | None = None
    ) -> list[Color]:
        """Parse and return a list of background colors for the gradient.

        Accepts the same color formats as ``parse_colors``.

        Args:
            bg_colors (Optional[Sequence[ColorType]]): Background colors, e.g.
                ``["#000033", "#330033"]``. A single color is applied as a solid
                fill; multiple colors are interpolated across the text. Defaults to
                None, which uses the terminal's default background.

        Returns:
            list[Color]: One background color per character.

        Raises:
            ColorParseError: If a color value cannot be parsed.
        """
        if not bg_colors:
            self._interpolate_bg_colors = False
            # Default to transparent/default background per character count
            fallback = Color.parse("default")
            color_count = max(1, len(self.colors))
            return [fallback] * color_count

        if len(bg_colors) == 1:
            # If only one background color is provided, do not interpolate
            self._interpolate_bg_colors = False
            c = bg_colors[0]
            try:
                normalized = Text._normalize_color(c)
            except Exception as exc:  # pragma: no cover - defensive
                raise ColorParseError(f"Unsupported background color: {c}") from exc
            return [normalized] * max(1, len(self.colors))

        # Multiple bg_colors: interpolate across provided stops
        self._interpolate_bg_colors = True
        parsed_bg: list[Color] = []
        for c in bg_colors:
            try:
                parsed_bg.append(Text._normalize_color(c))
            except Exception as exc:  # pragma: no cover - defensive
                raise ColorParseError(f"Unsupported background color: {c}") from exc
        return parsed_bg

    def interpolate_colors(self, colors: Sequence[Color] | None = None) -> list[Color]:
        """Interpolate colors across the text using gamma-correct blending.

        Args:
            colors: Color stops to blend. Defaults to None, which uses
                ``self.colors``.

        Returns:
            One color per character of the plain text (empty for empty text).

        Raises:
            ValueError: If there are no color stops.
        """
        colors = list(colors) if colors is not None else self.colors
        if not colors:
            raise ValueError("No colors to interpolate")

        text = self.plain
        length = len(text)
        if length == 0:
            return []
        num_colors = len(colors)
        if num_colors == 1:
            return [colors[0]] * length

        segments = num_colors - 1
        result: list[Color] = []

        GAMMA = 2.2

        def to_linear(v: int) -> float:
            """Convert an sRGB channel to linear light.

            Args:
                v: Channel value, 0-255.

            Returns:
                Linear-light value, 0-1.
            """
            return float((v / 255.0) ** GAMMA)

        def to_srgb(x: float) -> int:
            """Convert a linear-light value back to an sRGB channel.

            Args:
                x: Linear-light value, 0-1.

            Returns:
                Channel value, 0-255.
            """
            return int((x ** (1.0 / GAMMA)) * 255.0)

        for i in range(length):
            pos = i / (length - 1) if length > 1 else 0.0
            fidx = pos * segments
            idx = int(fidx)
            if idx >= segments:
                idx = segments - 1
                t = 1.0
            else:
                t = fidx - idx

            c0 = colors[idx].get_truecolor()
            c1 = colors[idx + 1].get_truecolor()

            lr = to_linear(c0.red) + (to_linear(c1.red) - to_linear(c0.red)) * t
            lg = to_linear(c0.green) + (to_linear(c1.green) - to_linear(c0.green)) * t
            lb = to_linear(c0.blue) + (to_linear(c1.blue) - to_linear(c0.blue)) * t

            r, g, b = to_srgb(lr), to_srgb(lg), to_srgb(lb)
            result.append(Color.from_rgb(r, g, b))

        return result

    def apply_gradient(self) -> None:
        """Apply interpolated colors as spans to each character in the text."""
        # Generate a color for each character
        colors = self.interpolate_colors(self.colors)
        if self._interpolate_bg_colors:
            # Generate a background color for each character if bg_colors are interpolated
            bg_colors = self.interpolate_colors(self.bg_colors)
        else:
            # If not interpolating background colors, use the first bg_color for all characters
            bg_colors = [self.bg_colors[0]] * len(colors)
        # Apply a style span for each character with its corresponding color
        for index, (color, bg_color) in enumerate(zip(colors, bg_colors)):
            # Build a style with the interpolated color
            span_style = Style(color=color, bgcolor=bg_color)
            # Stylize the single character range
            self.stylize(span_style, index, index + 1)

    def as_rich(self) -> RichText:
        """Return a plain ``rich.text.Text`` with styles and spans applied.

        This converts the current gradient-aware ``Text`` into a base
        ``rich.text.Text`` carrying the same plain content and span/style
        information. Useful when a consumer specifically needs the base type.
        """
        # Create a plain RichText that mirrors the source content and layout
        rich_text = RichText(
            self.plain,
            style=self.style,
            justify=self.justify,
            overflow=self.overflow,
            no_wrap=self.no_wrap,
            end=self.end,
            tab_size=self.tab_size,
        )

        # Copy internal spans from the source into the returned RichText.
        # Using the internal _spans attribute is acceptable here since both
        # classes share the same underlying implementation in rich.
        for span in getattr(self, "_spans", []):
            rich_text._spans.append(span)

        return rich_text

    @property
    def rich(self) -> RichText:
        """A plain ``rich.text.Text`` copy of this text (same as ``as_rich()``)."""
        return self.as_rich()

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> Iterable[Segment]:
        """Render Text while suppressing any output for empty content.

        For empty plain text, yield no segments at all (no stray newlines).
        Otherwise, delegate to the parent implementation and filter a final
        trailing `end` segment as required.

        Args:
            console: The console being rendered to.
            options: The console options for the current render.

        Yields:
            The rendered segments; none for empty text.
        """
        if self.plain == "":
            return
        for render_output in super().__rich_console__(console, options):
            if isinstance(render_output, Segment):
                # For empty Text,
                # filter out both the empty text Segment and the trailing end Segment.
                if self.plain == "" and render_output.text in ("", self.end):
                    continue
                yield render_output
            else:
                # Render nested renderable to segments, filter as needed
                for seg in console.render(render_output, options):
                    if self.plain == "" and seg.text in ("", self.end):
                        continue
                    yield seg


if __name__ == "__main__":
    # Example usage
    _console = Console(record=True, width=64)

    def gradient_text_example1() -> None:
        """Print the first example with a gradient."""
        default_colors = ["#ff0", "#9f0", "rgb(0, 255, 0)", "springgreen", "#00FFFF"]

        def example1_text(colors: Sequence[str] | None = None) -> RichText:
            """Generate example text with a simple two-color gradient.

            Args:
                colors: Color stops, e.g. ``["#f00", "#00f"]``. Defaults to None,
                    which uses the example's default colors.

            Returns:
                The example paragraph as gradient ``Text``.
            """
            text_colors = colors if colors is not None else default_colors
            example1_text = Text(
                'rich-gradient makes it easy to create text with smooth multi-color gradients! \
It is built on top of the amazing rich library, subclassing rich.text.Text. As such, you \
can make use of all the features rich.text.Text provides including:\n\n\t- [bold]bold text[/bold]\
\n\t- [italic]italic text[/italic]\n\t- [underline]underline text[/underline]" \
\n\t- [strike]strikethrough text[/strike]\n\t- [reverse]\
reverse text[/reverse]\n\t- Text alignment\n\t- \
Overflow handling\n\t- Custom styles and spans',
                colors=text_colors,
                bg_colors=["#000"],
            )
            example1_text.highlight_regex(r"rich.text.Text", "bold  cyan")
            example1_text.highlight_regex(r"rich-gradient|\brich", "bold white")
            return example1_text

        def example1_title(colors: Sequence[str] | None = None) -> RichText:
            """Generate example title text with a gradient.

            Args:
                colors: Color stops, e.g. ``["#f00", "#00f"]``. Defaults to None,
                    which uses the example's default colors.

            Returns:
                The example title as gradient ``Text``.
            """
            title_colors = colors if colors is not None else default_colors
            example1_title = Text(
                "Built on rich.text.Text",
                colors=title_colors,
                style="bold",
                justify="center",
            )
            return example1_title

        _console.print(
            Panel(
                example1_text(),
                width=64,
                title=example1_title(),
                padding=(1, 4),
            )
        )
        _console.save_svg(
            "docs/img/v0.3.4/built_on_rich_text.svg",
            title="rich-gradient",
            unique_id="text_example_1",
            theme=GRADIENT_TERMINAL_THEME,
        )

    gradient_text_example1()

    def gradient_text_basic_usage() -> None:
        """Print the second example with a random gradient."""
        _console.print(
            Panel(
                Text(
                    "To generate a [u]rich_gradient.text.Text[/u] instance, all you need \
is to pass it a string. If no colors are specified it will automatically \
generate a random gradient for you. Random gradients are generated from a \
[b]Spectrum[/b] which is a cycle of 17 colors that span the full RGB color space. \
Automatically generated gradients are always generated with consecutive colors.",
                ),
                title=Text(
                    "Basic Text Usage",
                    style="bold",
                ),
                padding=(1, 4),
                width=64,
            )
        )
        _console.save_svg(
            "docs/img/v0.3.4/gradient_text_basic_usage.svg",
            title="rich-gradient",
            unique_id="text_example_2",
            theme=GRADIENT_TERMINAL_THEME,
        )

    gradient_text_basic_usage()

    def gradient_text_rainbow_example() -> None:
        """Print the third example with a rainbow gradient."""
        _console.print(
            Panel(
                Text(
                    "If you like lots of colors, but don't want to write them all yourself... \
Good News! You can also generate a rainbow gradient by passing the `rainbow` \
argument to the `rich_gradient.text.Text` constructor. \
This will generate a gradient with the full spectrum of colors.",
                    rainbow=True,
                ),
                title=Text(
                    "Rainbow Text",
                    style="bold",
                ),
                padding=(1, 4),
                width=64,
            )
        )
        _console.save_svg(
            "docs/img/v0.3.4/gradient_text_rainbow_example.svg",
            title="rich-gradient",
            unique_id="text_example_3",
            theme=GRADIENT_TERMINAL_THEME,
        )

    gradient_text_rainbow_example()

    # Example 4: Custom color stops with hex codes
    def gradient_text_custom_colors(save: bool = True) -> None:
        """Print the text in a gradient with custom color stops.

        Args:
            save: Save the output as an SVG under ``docs/img``. Defaults to True.
        """
        specified_colors: Text = Text(
            text="""If you like to specify your own \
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
        - 'grey0'
        - 'purple4'
    - rich.color.Color objects

Just make sure to pass at least two colors... otherwise the gradient \
is superfluous!\n\nThis gradient uses:

    - 'magenta'
    - 'gold1'
    - '#0f0'""",
            colors=["magenta", "gold1", "#0f0"],
        )
        specified_colors.highlight_regex(r"magenta", "#ff00ff")
        specified_colors.highlight_regex(r"#9F0", "#99fF00")
        specified_colors.highlight_words(["gold1"], style="gold1")
        specified_colors.highlight_regex(r"springgreen", style="#00FF7F")
        specified_colors.highlight_regex(r"dodgerblue", style="#1E90FF")
        specified_colors.highlight_regex(r"grey0", style="grey0")
        specified_colors.highlight_regex(r"purple4", style="purple4")
        specified_colors.highlight_regex(r"#f09", style="#f09")
        specified_colors.highlight_regex(r"#ff0000|\(255, 0, 0\)", style="#f00")
        specified_colors.highlight_regex(r"tomato", style="#ff6347")
        specified_colors.highlight_regex(r"#00FFFF", style="#00FFFF")
        specified_colors.highlight_regex(
            r"rich_gradient\.color\.Color|rich_gradient\.style\.Style|rich\.color\.Color|'|white",
            style="italic white",
        )
        _console: Console = (
            Console(record=True, width=64) if save else Console(width=64)
        )
        _console.print(
            Panel(
                specified_colors,
                title=Text(
                    "Color Formats",
                    style="bold",
                ),
                padding=(1, 4),
                width=64,
            )
        )
        _console.save_svg(
            "docs/img/v0.3.4/gradient_text_custom_colors.svg",
            title="rich-gradient",
            unique_id="text_example_4",
            theme=GRADIENT_TERMINAL_THEME,
        )

    gradient_text_custom_colors()

    def long_text_example() -> None:
        """Example 5: Long text with a smooth gradient."""
        long_text_colors = ["magenta", "cyan"]
        long_text_str = (
            "If you are picky about your colors, but prefer simpler gradients, Text will smoothly \
interpolate between two or more colors. This means you can specify a list of colors, or even just \
two colors and Text will generate a smooth gradient between them.\n\nCillum proident deserunt \
est exercitation laborum eu incididunt ex est in aute enim tempor magna. Do nisi sint anim. \
Sint ipsum amet consequat proident magna consectetur amet aliquip commodo Lorem labore. \
Consectetur adipisicing aute laborum cillum amet voluptate consectetur aliqua mollit eiusmod \
nostrud ut. Elit ex cupidatat ex aliquip id magna incididunt dolor veniam. Ex Lorem duis ut \
ullamco laborum fugiat consequat do amet ullamco. Occaecat ut aliqua irure excepteur minim \
excepteur voluptate duis exercitation occaecat."
        )

        long_text = Text(
            long_text_str, colors=long_text_colors, style="bold", justify="center"
        )

        _console.print(
            Panel(
                long_text,
                padding=(1, 4),
                width=64,
                title=Text(
                    "Two Color Gradient Text",
                    style="bold white",
                ),
                border_style="bold cyan",
            )
        )
        _console.save_svg(
            "docs/img/v0.3.4/long_text_with_two_color_gradient.svg",
            title="rich-gradient",
            unique_id="text_example_5",
            theme=GRADIENT_TERMINAL_THEME,
        )

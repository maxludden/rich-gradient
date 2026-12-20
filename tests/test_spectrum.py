"""
Test suite for Spectrum class covering color generation, inversion, style matching, and hex code consistency.
"""

from typing import Any

import pytest
from rich.color import Color, ColorParseError
from rich.style import Style

from rich_gradient.spectrum import Spectrum


def test_spectrum_default_length():
    """
    Test that Spectrum generates the default number of colors and all are Color instances.
    """
    spectrum = Spectrum()
    assert len(spectrum.colors) == 17
    assert all(isinstance(c, Color) for c in spectrum.colors)


def test_spectrum_invert_flag():
    """
    Test that the invert flag reverses the color order in Spectrum.
    """
    spectrum_normal = Spectrum(hues=5, invert=False).colors
    spectrum_inverted = list(reversed(spectrum_normal))
    assert spectrum_normal != spectrum_inverted
    assert spectrum_normal == list(reversed(spectrum_inverted))


def test_spectrum_styles_match_colors():
    """
    Test that each style in Spectrum matches its corresponding color's hex code.
    """
    spectrum = Spectrum(hues=10)
    # all styles should be Style instances and have a color
    assert all(isinstance(s, Style) for s in spectrum.styles)
    assert all(s.color is not None for s in spectrum.styles)
    # compare lists of hex strings (lowercase) to ensure exact correspondence
    style_hexes = [
        str(s.color.get_truecolor().hex).lower()
        for s in spectrum.styles
        if s.color is not None
    ]
    color_hexes = [c.get_truecolor().hex.lower() for c in spectrum.colors]
    assert style_hexes == color_hexes


def test_spectrum_accepts_string_styles() -> None:
    """Spectrum should parse string styles assigned after construction."""
    spectrum = Spectrum(hues=2)
    spectrum_any: Any = spectrum
    spectrum_any.styles = ["bold red", Style(color="blue")]
    styles = [style for style in spectrum.styles if isinstance(style, Style)]

    assert len(styles) == 2
    assert styles[0].bold
    assert styles[0].color is not None
    assert styles[1].color is not None


def test_spectrum_hex_matches_color():
    """
    Test that the hex property matches the hex codes of the colors in Spectrum.
    """
    spectrum = Spectrum(hues=8)
    assert len(spectrum.hex) == 8
    assert [h.lower() for h in spectrum.hex] == [
        c.get_truecolor().hex.lower() for c in spectrum.colors
    ]


def test_spectrum_accepts_css_and_short_hex_palette_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Palette values the config accepts (CSS names, #abc) must build a Spectrum.

    ``Color.parse`` is swapped for a strict stub (6-digit hex only) so the test
    fails if Spectrum bypasses the Rich-first fallback parser, even though
    rich-color-ext normally patches ``Color.parse`` to accept these values.
    """
    import rich_gradient.spectrum as spectrum_module

    original = Color.parse

    def strict_parse(value: str) -> Color:
        if len(value) == 7 and value.startswith("#"):
            return original(value)
        raise ColorParseError(f"strict stub rejects {value!r}")

    monkeypatch.setattr(Color, "parse", staticmethod(strict_parse))
    palette = {"a": "rebeccapurple", "b": "#0f0", "c": "tomato", "d": "#00f"}
    monkeypatch.setattr(spectrum_module, "COLOR_STOPS", palette)
    spectrum = spectrum_module.Spectrum(hues=2, seed=1)
    assert len(spectrum.colors) == 2


def test_preview_table_headers_match_columns() -> None:
    """Each preview-table header names what its column actually shows."""
    spectrum = Spectrum(hues=3, seed=1)
    table = spectrum.__rich__()
    headers = [str(column.header) for column in table.columns]
    assert headers == ["Sample", "Name", "Hex", "RGB"]

    cells = {
        str(column.header): [str(cell) for cell in column.cells]
        for column in table.columns
    }
    truecolor = spectrum.colors[0].get_truecolor()
    assert cells["Name"][0] == spectrum.names[0].capitalize()
    assert cells["Hex"][0].strip() == truecolor.hex.upper()
    assert cells["RGB"][0].startswith("rgb(")
    assert str(truecolor.red) in cells["RGB"][0]

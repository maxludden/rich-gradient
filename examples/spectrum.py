"""Render the Spectrum table for documentation."""

from __future__ import annotations

from _common import save_svg
from rich.console import Console

from rich_gradient.spectrum import Spectrum


def main() -> None:
    """Render the Spectrum table and save it as an SVG."""
    console = Console(record=True, width=88)
    console.print(Spectrum(hues=17, seed=42), justify="center")
    save_svg(console, "spectrum.svg")


if __name__ == "__main__":
    main()

"""Tests for ``examples/_common.py``, the helper that writes the docs images."""

from __future__ import annotations

import importlib.util
import io
from pathlib import Path
from types import ModuleType

import pytest
from rich.color import Color
from rich.console import Console
from rich.style import Style

COMMON = Path(__file__).resolve().parents[1] / "examples" / "_common.py"

pytestmark = pytest.mark.skipif(
    not COMMON.is_file(), reason="examples/ is not shipped in the source distribution"
)


@pytest.fixture
def common() -> ModuleType:
    """Load ``examples/_common.py`` as a module without putting it on sys.path.

    Returns:
        The loaded module.
    """
    spec = importlib.util.spec_from_file_location("examples_common", COMMON)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_save_svg_writes_utf8_declaration(
    common: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``save_svg`` writes UTF-8 with an XML declaration before the ``<svg>``."""
    monkeypatch.setattr(common, "IMG_DIR", tmp_path)
    console = Console(record=True, width=20, file=io.StringIO())
    console.print("╭──╮ •")

    common.save_svg(console, "out.svg", unique_id="test")

    data = (tmp_path / "out.svg").read_bytes()
    assert data.startswith(common.XML_DECLARATION.encode())
    assert "╭".encode() in data


@pytest.mark.parametrize(
    ("style", "blank"),
    [
        (None, True),
        (Style(bold=True), True),
        (Style(bgcolor="default"), True),
        (Style(bgcolor=Color.default()), True),
        (Style(bgcolor="red"), False),
        (Style(reverse=True), False),
        (Style(underline=True), False),
        (Style(underline2=True), False),
        (Style(overline=True), False),
        (Style(strike=True), False),
    ],
)
def test_is_blank_style(common: ModuleType, style: Style | None, blank: bool) -> None:
    """Only styles that paint nothing on a space count as blank."""
    assert common._is_blank_style(style) is blank

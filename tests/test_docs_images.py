"""Guard the images in ``docs/img``.

Published PyPI READMEs load some of these images by URL from ``main``, so they
must never move. Every other image must be used by a docs page, the README,
``zensical.toml`` or an example script, and every image link must resolve.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
IMG = DOCS / "img"

pytestmark = pytest.mark.skipif(
    not IMG.is_dir() and not (ROOT / ".git").exists(),
    reason="docs/img is not shipped in the source distribution",
)

#: Images that released READMEs (v0.3.12 to v0.4.5) load from ``main`` by URL.
#: Moving, renaming or deleting any of them breaks those PyPI pages.
PINNED: tuple[str, ...] = (
    "getting_started.svg",
    "hello_world.svg",
    "rich-gradient.svg",
    "text-four-colors.svg",
    "text-rainbow.svg",
    "text-still-rich-text.svg",
    "two_color_gradient.svg",
    "uv-badge.svg",
    "v0.3.3/two_color_gradient.svg",
    "v0.3.4/built_on_rich_text.svg",
    "v0.3.4/gradient_text_custom_colors.svg",
    "v0.3.4/text_rainbow_gradient_with_code.svg",
)

_MAIN_URL = re.compile(
    r"https://raw\.githubusercontent\.com/maxludden/rich-gradient/"
    r"(?:refs/heads/)?main/docs/img/([\w./-]+)"
)
_RELATIVE = re.compile(r"""["'(]img/([\w./-]+)""")
_TOML_IMAGE = re.compile(r"""["']img/([\w./-]+)["']""")
_QUOTED_NAME = re.compile(r"""["']([\w./-]+\.(?:svg|png|gif|mp4))["']""")


def _image_files() -> list[str]:
    """Return every file under ``docs/img`` as a path relative to it.

    Returns:
        Sorted POSIX paths such as ``"panel-overview.svg"``.
    """
    return sorted(
        p.relative_to(IMG).as_posix()
        for p in IMG.rglob("*")
        if p.is_file() and not p.name.startswith(".")
    )


def _linked_images() -> set[str]:
    """Collect the images that the docs pages and README link to.

    Returns:
        Paths relative to ``docs/img``.
    """
    linked: set[str] = set()
    for page in DOCS.rglob("*.md"):
        text = page.read_text(encoding="utf-8")
        if page.name != "CHANGELOG.md":
            linked.update(_RELATIVE.findall(text))
    linked.update(_MAIN_URL.findall((ROOT / "README.md").read_text(encoding="utf-8")))
    return linked


@pytest.mark.parametrize("name", PINNED)
def test_pinned_image_exists(name: str) -> None:
    """Every image a released README loads from ``main`` is still there."""
    assert (IMG / name).is_file(), f"docs/img/{name} is loaded by a PyPI README"


def test_linked_images_exist() -> None:
    """Every image the docs pages and README link to exists."""
    missing = sorted(name for name in _linked_images() if not (IMG / name).is_file())
    assert not missing, f"missing images: {missing}"


def _theme_images() -> set[str]:
    """Collect the images ``zensical.toml`` uses, such as the logo and favicon.

    Returns:
        Paths relative to ``docs/img``.
    """
    return set(_TOML_IMAGE.findall((ROOT / "zensical.toml").read_text("utf-8")))


def _example_outputs() -> set[str]:
    """Collect the image names the example scripts pass as string literals.

    Returns:
        Paths relative to ``docs/img``.
    """
    names: set[str] = set()
    for script in (ROOT / "examples").glob("*.py"):
        names.update(_QUOTED_NAME.findall(script.read_text(encoding="utf-8")))
    return names


def test_theme_images_exist() -> None:
    """The logo and favicon that ``zensical.toml`` names exist."""
    missing = sorted(name for name in _theme_images() if not (IMG / name).is_file())
    assert not missing, f"missing theme images: {missing}"


def test_no_unused_images() -> None:
    """Every image is pinned, linked, used by the theme, or written by an example."""
    used = set(PINNED) | _linked_images() | _theme_images() | _example_outputs()
    unused = [name for name in _image_files() if name not in used]
    assert not unused, f"unused images in docs/img: {unused}"


#: Folders whose images are frozen; no script rewrites them.
FROZEN_DIRS: tuple[str, ...] = ("v0.3.3/", "v0.3.4/")

#: Comment Rich writes into every SVG it exports; hand-made images lack it.
_RICH_MARKER = b"Generated with Rich"


def _generated_svgs() -> list[str]:
    """Return the Rich-exported SVGs that example scripts still write.

    Returns:
        Paths relative to ``docs/img``, leaving out frozen folders and
        hand-made SVGs such as badges.
    """
    return [
        name
        for name in _image_files()
        if name.endswith(".svg")
        and not name.startswith(FROZEN_DIRS)
        and _RICH_MARKER in (IMG / name).read_bytes()
    ]


@pytest.mark.parametrize("name", _generated_svgs() or ["<none>"])
def test_svg_declares_utf8(name: str) -> None:
    """Every generated SVG must declare UTF-8 so Quick Look reads it correctly.

    Without the declaration macOS Quick Look decodes the file as Latin-1 and
    box-drawing characters render as mojibake.
    """
    if name == "<none>":
        pytest.skip("no generated SVGs in docs/img")
    head = (IMG / name).read_bytes()[:80]
    assert head.startswith(b'<?xml version="1.0" encoding="UTF-8"?>'), name

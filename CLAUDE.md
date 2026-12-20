# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`rich-gradient` is a renderable library for [Rich](https://github.com/Textualize/rich) that layers smooth foreground/background gradients on top of Rich renderables (text, panels, rules, markdown, tables, trees, etc.), including animated variants. As of v0.3.12 the CLI was split out into the sibling package [`rich-gradient-cli`](../rich-gradient-cli) — this repo is the core renderable library only; there is no `cli.py` here anymore.

## Commands

Use `uv` for everything — do not use bare `pip`/`python`.

- Install: `uv sync`
- Run all tests: `uv run pytest`
- Run a single test file/case: `uv run pytest tests/test_gradient.py -k test_name`
- Run benchmarks: `uv run pytest tests/benchmark_perf.py`
- Lint and format: `uv run ruff check .` and `uv run ruff format .` (ruff is the only formatter; pre-commit runs both)
- Type check: `uv run mypy` (strict mode, configured in `pyproject.toml`)
- Build docs locally: `uv run zensical serve`
- Build docs (CI check): `uv run zensical build --clean`
- Build wheel: `uv build`

`tests/conftest.py` inserts `src/` onto `sys.path`, so tests run against the working tree without an editable install.

Before committing, run `uv run pytest` and `uv run zensical build --clean` — CI expects both to pass with no extra environment variables.

## Architecture

- **`gradient.py`** (`Gradient`) is the core wrapper: it takes any Rich `ConsoleRenderable` and injects per-character gradient/highlight styling. Panels, rules, markdown, and table/tree/columns/pretty/syntax wrappers are all built on top of this.
- **`text.py`** (`Text`) subclasses `rich.text.Text` directly rather than wrapping — use it when you want a drop-in `Text` replacement with gradient spans baked into the text itself.
- **`animated_*.py`** modules (`animated_gradient.py`, `animated_panel.py`, `animated_text.py`, `animated_rule.py`, `animated_markdown.py`) wrap `rich.live.Live` for live-updating gradients. They all consult `config.animation_enabled` — keep that wiring intact when touching animation flags. The animated classes default to `animate=True` and `AnimatedGradient.get_animated()` ANDs it with `config.animation_enabled`, read at call time, so the global setting acts as a kill switch. Static Gradient-based wrappers take `animate: bool = False` and pass it to `Gradient` (where it only disables the highlight-map cache); `Gradient(animated=...)` is a deprecated alias.
- **`border_only`** on `Panel`/`AnimatedPanel`: `_ExpandingRichPanel.mark_border` tags the border style with a `Style(meta=...)` marker while rendering (Rich also draws the title/subtitle in that style), and the panels' `_merge_styles` applies the gradient only to marked cells via `panel._merge_border_only`, stripping the marker.
- **`inspect.py`** (`Inspect`, `inspect`) builds on Rich's private `rich._inspect.Inspect`: it frames `Inspect._render()` in a gradient `Panel` and overrides `_merge_styles` to keep segments Rich already colored (`keep_value_colors`). The module name matches the package-level `inspect` function, so import the class with `from rich_gradient.inspect import Inspect` rather than `import rich_gradient.inspect as ...`.
- **`progress_bar.py`** (`ProgressBar`, `GradientBarColumn`) resolves its palette once at construction (`_resolve_palette`) because `BarColumn.render()` builds a new bar every refresh; per-state colors come from `_stops_for()`. The pulse mirrors Rich's `_render_pulse` timing and wave but blends per-cell gradient colors.
- **`config.py`** (`RichGradientConfig`) merges defaults, `~/.rich-gradient/config.json`, and env vars (e.g. `RICH_GRADIENT_HOME_DIR`, `RICH_GRADIENT_COLORS`) via `_deep_update`. When adding a config option, update `RichGradientConfig.DEFAULT_CONFIG` and make sure both the JSON and env-var override paths reach it. `reload_config()` in `__init__.py` refreshes the package-level `config`/`CONFIG` aliases — tests that touch config (`test_config.py`) rely on this hook rather than reimporting the module.
- **`_color_ext.py`** auto-installs `rich_color_ext` at import time (`__init__.py` calls `rc_install()` if not already installed). Avoid adding new top-level import-time side effects — they can trigger circular imports here.
- **`spectrum.py`** (`Spectrum`) generates reproducible color stops/palettes (seedable) used by the rainbow-gradient code paths. `validate_hues` enforces the shared `hues >= 2` minimum for `Spectrum`, `Text`, and `Gradient`.
- **`repeat_scale`** defaults to `None` on `Gradient` and the static wrappers; `Gradient._ramp_stops()` derives it from the color stops (1.0 for two colors, 2.0 for three or more, mirroring background stops to match) so the first and last colors are both reached. The animated classes keep explicit defaults.
- **`_gradient_ramp.py`** provides a cached gradient ramp so foreground/background styles are precomputed per render span and reused across segment lookups (perf-sensitive; covered by `tests/benchmark_perf.py`).
- **`_highlight.py`** implements the highlight-ingestion patterns (`_ingest_init_highlight_*`) shared across `Gradient` and related renderables — both mappings and sequences of highlight rules are accepted; follow the existing patterns there rather than re-parsing highlight args ad hoc.
- Color/style inputs are normalized rather than restricted to one format: CSS names, hex strings, RGB tuples, and `rich.color.Color` objects should all work anywhere a color is accepted. Reuse `Text._normalize_color` / `Gradient._to_color_triplets`, which parse strings through `_color_ext.parse_color` (Rich's parser first, `rich-color-ext` as the fallback), instead of writing new parsing. Names Rich defines keep Rich's meaning, so `"red"` is ANSI red, not CSS red.
- Gamma-correct interpolation (`_GAMMA_CORRECTION = 2.2` in `gradient.py`) is load-bearing for the tests — several assertions in `tests/test_gradient.py` are pinned to this value; don't change it without updating the whole gradient-math test suite.

## Docs & assets

- `docs/*.md` + `zensical.toml` build the published site with [Zensical](https://zensical.org) (the project moved off MkDocs; there is no `mkdocs.yml`). Output goes to `site/`, a build artifact — don't hand-edit it. The site uses the sibling [`zensical-gradient-theme`](../zensical-gradient-theme) package (`name = "gradient"` in `zensical.toml`, installed via the `docs` group), which supplies the palette, fonts, features, CSS and copy-link JS — restyle it there, or add an `extra_css` here only for rich-gradient-specific tweaks. `pyproject.toml` exempts the theme from `exclude-newer` so fresh releases resolve. Pushes to `main` publish the site to GitHub Pages via `.github/workflows/docs.yml`; `zensical build` itself never deploys.
- User guides are `docs/<feature>.md`; the API page for the same feature is `docs/reference/<module>.md` (a guide link plus `::: rich_gradient.<module>.<Class>`). List new pages in the `zensical.toml` nav. When a published page moves, add its old path to `[project.plugins.redirects.redirect_maps]` there.
- Examples are one script per feature, named after it (`examples/panel.py`), and save images through `examples/_common.py`. Never name one after a standard-library module (`json.py`, `inspect.py`): running any example puts `examples/` first on `sys.path`. Keep demos there, not in `__main__` blocks in the package.
- READMEs already published on PyPI load images from `docs/img/` on `main` by URL. `PINNED` in `tests/test_docs_images.py` lists them; never move, rename or delete those files, even if nothing in the repo references them. `docs/img/v0.3.3/` and `docs/img/v0.3.4/` are frozen: no script writes there. When the README needs a new or renamed image, add a new file and add it to `PINNED` once that README ships.
- `tests/test_docs_images.py` also fails on an image link that doesn't resolve and on an image in `docs/img/` that nothing uses, so delete an image together with its last reference.
- The animation demos are MP4s (`docs/img/animated-*.mp4`, shown with `<video>` in `docs/animation.md`), not GIFs: an H.264 MP4 of the same recording is about 85% smaller.
- Docs SVGs are generated by scripts in `examples/`; regenerate them before committing if you change rendering behavior, or CI-published docs will show stale screenshots.
- When changing a public API, update `docs/*.md` and the corresponding `examples/*.py` together so docs and screenshots stay in sync.

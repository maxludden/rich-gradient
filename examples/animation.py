"""Play every animated renderable for a few seconds each."""

from __future__ import annotations

import time

from rich.console import Console
from rich.markdown import Markdown

from rich_gradient import (
    AnimatedGradient,
    AnimatedMarkdown,
    AnimatedPanel,
    AnimatedRule,
    AnimatedText,
)

SECONDS = 3.0


def text() -> None:
    """Swap the content of an ``AnimatedText`` while it runs."""
    animated = AnimatedText("Loading...", rainbow=True, refresh_per_second=30.0)
    animated.start()
    try:
        time.sleep(1)
        animated.update_text("Almost there...")
        time.sleep(1)
        animated.update_text("Done!")
        time.sleep(1)
    finally:
        animated.stop()


def gradient() -> None:
    """Animate a gradient around an ordinary Rich renderable."""
    AnimatedGradient(
        Markdown("**Animated gradients**\n\n- wrap any renderable\n- highlight words"),
        rainbow=True,
        highlight_words={"highlight": "bold white"},
        duration=SECONDS,
    ).run()


def panel() -> None:
    """Animate a panel whose text is centered with ``text_justify``."""
    AnimatedPanel(
        "Centered [b]AnimatedPanel[/b] text",
        title="Centered",
        text_justify="center",
        rainbow=True,
        duration=SECONDS,
    ).run()


def rule() -> None:
    """Animate a titled rule."""
    AnimatedRule(title="AnimatedRule", rainbow=True, duration=SECONDS).run()


def markdown() -> None:
    """Animate rendered Markdown."""
    AnimatedMarkdown(
        "# AnimatedMarkdown\n\n- headings\n- lists",
        rainbow=True,
        duration=SECONDS,
    ).run()


def main() -> None:
    """Run each animation in turn."""
    console = Console()
    for demo in (text, gradient, panel, rule, markdown):
        demo()
        console.line()


if __name__ == "__main__":
    main()

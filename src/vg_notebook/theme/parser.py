"""Style string parser for theme definitions."""

from __future__ import annotations

import re
from collections.abc import Mapping

from rich.color import Color, ColorParseError
from rich.errors import StyleSyntaxError
from rich.style import Style

Palette = Mapping[str, str]
"""Palette colour name → ``#rrggbb``."""

REFERENCE_PREFIX = "$"
"""Marks a palette reference in a style (``"bold $pink"``)."""

HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")


def is_hex_color(value: object) -> bool:
    """Whether ``value`` is a ``#rrggbb`` colour (the only form a palette accepts)."""
    return isinstance(value, str) and HEX_COLOR.fullmatch(value) is not None


def resolve_reference(word: str, palette: Palette | None) -> str:
    """``word`` with a ``$name`` reference replaced by its palette colour.

    Raises:
        ColorParseError: ``word`` is a reference that is not in ``palette`` (or there is
            no palette)
    """
    if not word.startswith(REFERENCE_PREFIX):
        return word
    color = (palette or {}).get(word[len(REFERENCE_PREFIX) :])
    if color is None:
        raise ColorParseError(f"unknown palette colour {word!r}")
    return color


def resolve_color(value: object, palette: Palette | None = None) -> str | None:
    """``value`` as a colour Rich understands (``$name`` resolved), or None if it is not one."""
    if not isinstance(value, str):
        return None
    try:
        color = resolve_reference(value, palette)
        Color.parse(color)
    except ColorParseError:
        return None
    return color


def is_color(value: object, palette: Palette | None = None) -> bool:
    """Whether ``value`` is a colour (``"#ff79c6"``, ``"cyan"``, or ``"$pink"`` in ``palette``)."""
    return resolve_color(value, palette) is not None


class StyleParser:
    """Parses style strings into Rich Style objects.

    Style strings can contain:
    - Modifiers: bold, italic, underline, strikethrough/strike, dim
    - Colors: Named colors, hex codes (e.g., "#ff79c6") or palette references ("$pink")
    - Background: "on <color>"

    Examples:
        - "bold #ff79c6"
        - "italic underline #8be9fd"
        - "bold underline #282a36 on #f1fa8c"
        - "strike dim"
        - "bold $background on $yellow" (with a palette)
    """

    # Recognized style modifiers
    MODIFIERS = {
        "bold": "bold",
        "italic": "italic",
        "underline": "underline",
        "strikethrough": "strike",
        "strike": "strike",
        "dim": "dim",
    }

    @classmethod
    def try_parse(cls, value: object, palette: Palette | None = None) -> Style | None:
        """Parse ``value`` like :meth:`parse`, or return None if it is not a valid style."""
        if not isinstance(value, str):
            return None
        try:
            return cls.parse(value, palette)
        except (ColorParseError, StyleSyntaxError):
            return None

    @classmethod
    def parse(cls, style_str: str, palette: Palette | None = None) -> Style:
        """Parse a style string into a Rich Style object.

        Args:
            style_str: Space-separated style specification
            palette: Colours that ``$name`` references resolve to

        Returns:
            Rich Style object

        Raises:
            ColorParseError: A colour is not valid, or a reference is not in ``palette``

        Examples:
            >>> StyleParser.parse("bold #ff79c6")
            Style(color='#ff79c6', bold=True)

            >>> StyleParser.parse("italic underline #8be9fd")
            Style(color='#8be9fd', italic=True, underline=True)
        """
        parts = style_str.split()

        color = None
        bgcolor = None
        modifiers = {
            "bold": False,
            "italic": False,
            "underline": False,
            "strike": False,
            "dim": False,
        }

        i = 0
        while i < len(parts):
            part = parts[i]

            # Check for background color marker
            if part == "on" and i + 1 < len(parts):
                bgcolor = resolve_reference(parts[i + 1], palette)
                i += 2
                continue

            # Check for modifier
            if part in cls.MODIFIERS:
                modifier_key = cls.MODIFIERS[part]
                modifiers[modifier_key] = True
            else:
                # Assume it's a color
                color = resolve_reference(part, palette)

            i += 1

        return Style(
            color=color,
            bgcolor=bgcolor,
            bold=modifiers["bold"],
            italic=modifiers["italic"],
            underline=modifiers["underline"],
            strike=modifiers["strike"],
            dim=modifiers["dim"],
        )

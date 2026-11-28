"""Style string parser for theme definitions."""

from __future__ import annotations

from rich.color import Color, ColorParseError
from rich.errors import StyleSyntaxError
from rich.style import Style


def is_color(value: object) -> bool:
    """Whether ``value`` is a colour string Rich understands (``"#ff79c6"``, ``"cyan"``)."""
    if not isinstance(value, str):
        return False
    try:
        Color.parse(value)
    except ColorParseError:
        return False
    return True


class StyleParser:
    """Parses style strings into Rich Style objects.

    Style strings can contain:
    - Modifiers: bold, italic, underline, strikethrough/strike, dim
    - Colors: Named colors or hex codes (e.g., "#ff79c6")
    - Background: "on <color>"

    Examples:
        - "bold #ff79c6"
        - "italic underline #8be9fd"
        - "bold underline #282a36 on #f1fa8c"
        - "strike dim"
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
    def try_parse(cls, value: object) -> Style | None:
        """Parse ``value`` like :meth:`parse`, or return None if it is not a valid style."""
        if not isinstance(value, str):
            return None
        try:
            return cls.parse(value)
        except (ColorParseError, StyleSyntaxError):
            return None

    @classmethod
    def parse(cls, style_str: str) -> Style:
        """Parse a style string into a Rich Style object.

        Args:
            style_str: Space-separated style specification

        Returns:
            Rich Style object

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
                bgcolor = parts[i + 1]
                i += 2
                continue

            # Check for modifier
            if part in cls.MODIFIERS:
                modifier_key = cls.MODIFIERS[part]
                modifiers[modifier_key] = True
            else:
                # Assume it's a color
                color = part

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

"""Keyboard key constants for vg-notebook.

Usage:
    from vg_notebook.editing.keys import KeyEnum

    if event.key == KeyEnum.ENTER:
        ...

    Binding(KeyEnum.CTRL_S, "save_file", "Save", show=True),
"""

from __future__ import annotations

import sys
from enum import StrEnum


class KeyEnum(StrEnum):
    """All keyboard keys used across the application."""

    ENTER = "enter"
    ESCAPE = "escape"
    TAB = "tab"
    BACKSPACE = "backspace"
    DELETE = "delete"
    F2 = "f2"
    F3 = "f3"
    F4 = "f4"
    F7 = "f7"
    SHIFT_F3 = "shift+f3"
    SHIFT_ENTER = "shift+enter"
    HOME = "home"
    RIGHT = "right"
    LEFT = "left"
    DOWN = "down"
    UP = "up"

    SHIFT_TAB = "shift+tab"
    SHIFT_LEFT = "shift+left"
    SHIFT_RIGHT = "shift+right"
    SHIFT_UP = "shift+up"
    SHIFT_DOWN = "shift+down"
    SHIFT_PAGE_UP = "shift+pageup"
    SHIFT_PAGE_DOWN = "shift+pagedown"

    CTRL_Q = "ctrl+q"
    CTRL_F = "ctrl+f"
    CTRL_O = "ctrl+o"
    CTRL_R = "ctrl+r"
    CTRL_G = "ctrl+g"
    CTRL_S = "ctrl+s"
    CTRL_SHIFT_S = "ctrl+shift+s"
    CTRL_W = "ctrl+w"
    CTRL_B = "ctrl+b"
    CTRL_N = "ctrl+n"
    CTRL_P = "ctrl+p"
    CTRL_A = "ctrl+a"
    CTRL_Z = "ctrl+z"
    CTRL_Y = "ctrl+y"
    CTRL_D = "ctrl+d"
    CTRL_C = "ctrl+c"
    CTRL_X = "ctrl+x"
    CTRL_V = "ctrl+v"
    CTRL_COMMA = "ctrl+comma"
    CTRL_T = "ctrl+t"
    CTRL_PAGEDOWN = "ctrl+pagedown"
    CTRL_PAGEUP = "ctrl+pageup"
    CTRL_UP = "ctrl+up"
    CTRL_LEFT = "ctrl+left"
    CTRL_RIGHT = "ctrl+right"
    CTRL_BACKSPACE = "ctrl+backspace"
    CTRL_DELETE = "ctrl+delete"
    CTRL_SHIFT_LEFT = "ctrl+shift+left"
    CTRL_SHIFT_RIGHT = "ctrl+shift+right"

    CTRL_1 = "ctrl+1"
    CTRL_2 = "ctrl+2"
    CTRL_3 = "ctrl+3"
    CTRL_4 = "ctrl+4"
    CTRL_5 = "ctrl+5"
    CTRL_6 = "ctrl+6"
    CTRL_7 = "ctrl+7"
    CTRL_8 = "ctrl+8"
    CTRL_9 = "ctrl+9"

    ALT_TAB = "alt+tab"
    ALT_ENTER = "alt+enter"
    ALT_C = "alt+c"
    ALT_P = "alt+p"
    ALT_Z = "alt+z"
    ALT_A = "alt+a"
    ALT_LEFT = "alt+left"
    ALT_RIGHT = "alt+right"
    ALT_BACKSPACE = "alt+backspace"
    ALT_DELETE = "alt+delete"
    ALT_SHIFT_LEFT = "alt+shift+left"
    ALT_SHIFT_RIGHT = "alt+shift+right"

    SUPER_A = "super+a"
    SUPER_C = "super+c"
    SUPER_X = "super+x"
    SUPER_V = "super+v"
    SUPER_W = "super+w"


# ==================== macOS Option key ====================
#
# A macOS terminal that does not treat Option as Meta (Terminal.app's default) sends
# the character Option types instead of an alt+ key: Option+P -> "π". The table holds
# what Option+<letter> types in the US, ABC, British, Spanish, Latin American and
# Portuguese layouts (checked with macOS's UCKeyTranslate).

MACOS_OPTION_CHARACTERS: dict[str, tuple[str, ...]] = {
    "p": ("π",),
    "z": ("Ω",),
    "c": ("ç", "©"),
    "a": ("å",),
}
"""Letter -> the characters Option+<letter> types on macOS."""

# Textual's key names for those characters (letters keep their character, symbols
# get their lowercased Unicode name).
_OPTION_KEY_NAMES: dict[str, str] = {"©": "copyright_sign"}

OPTION_SHORTCUTS: dict[str, str] = {
    "toggle_split_preview": KeyEnum.ALT_P,
    "toggle_word_wrap": KeyEnum.ALT_Z,
    "find_toggle_case": KeyEnum.ALT_C,
    "find_replace_all": KeyEnum.ALT_A,
}
"""Binding id -> its ``alt+<letter>`` key, for the bindings Option also reaches on macOS."""


def is_macos() -> bool:
    """True on macOS (read on every call, so tests can patch it)."""
    return sys.platform == "darwin"


def _option_key_names(letter: str) -> tuple[str, ...]:
    return tuple(_OPTION_KEY_NAMES.get(ch, ch) for ch in MACOS_OPTION_CHARACTERS[letter])


def platform_keymap() -> dict[str, str]:
    """Default keys added on this platform (binding id -> keys); empty outside macOS."""
    if not is_macos():
        return {}
    keymap: dict[str, str] = {}
    for binding_id, key in OPTION_SHORTCUTS.items():
        letter = key.rpartition("+")[2]
        keymap[binding_id] = ",".join((key, *_option_key_names(letter)))
    return keymap


def option_character_keys() -> frozenset[str]:
    """Key names of the Option characters that run shortcuts here; empty outside macOS."""
    if not is_macos():
        return frozenset()
    return frozenset(
        name for letter in MACOS_OPTION_CHARACTERS for name in _option_key_names(letter)
    )


def shortcut_label(label: str, *, macos: bool | None = None) -> str:
    """A shortcut's display name for this platform: ``Alt+`` reads ``Option+`` on macOS."""
    if macos is None:
        macos = is_macos()
    return label.replace("Alt+", "Option+") if macos else label

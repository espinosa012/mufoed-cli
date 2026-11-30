"""Keyboard key constants for vg-notebook.

Usage:
    from vg_notebook.editing.keys import KeyEnum

    if event.key == KeyEnum.ENTER:
        ...

    Binding(KeyEnum.CTRL_S, "save_file", "Save", show=True),
"""

from __future__ import annotations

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

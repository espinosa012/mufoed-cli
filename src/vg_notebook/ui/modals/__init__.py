"""Modal dialogs for vg-notebook."""

from .confirm_modal import ConfirmModal
from .delete_confirm_modal import DeleteConfirmModal
from .diff_modal import DiffModal
from .filename_prompt_modal import FilenamePromptModal
from .goto_line_modal import GotoLineModal
from .info_modal import InfoModal
from .save_discard_modal import SaveDiscardCancelModal
from .settings_modal import SettingsModal
from .text_prompt_modal import TextPromptModal

__all__ = [
    "SaveDiscardCancelModal",
    "FilenamePromptModal",
    "GotoLineModal",
    "DeleteConfirmModal",
    "DiffModal",
    "ConfirmModal",
    "InfoModal",
    "SettingsModal",
    "TextPromptModal",
]

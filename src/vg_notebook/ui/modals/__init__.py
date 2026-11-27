"""Modal dialogs for vg-notebook."""

from .save_discard_modal import SaveDiscardCancelModal
from .filename_prompt_modal import FilenamePromptModal
from .delete_confirm_modal import DeleteConfirmModal
from .info_modal import InfoModal
from .settings_modal import SettingsModal

__all__ = [
    "SaveDiscardCancelModal",
    "FilenamePromptModal",
    "DeleteConfirmModal",
    "InfoModal",
    "SettingsModal",
]

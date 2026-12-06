"""Language-specific editing assistants."""

from mufoed_cli.editing.assistants.base import EditingAssistant
from mufoed_cli.editing.assistants.env_assistant import EnvAssistant
from mufoed_cli.editing.assistants.json_assistant import JsonAssistant
from mufoed_cli.editing.assistants.markdown_assistant import MarkdownAssistant
from mufoed_cli.editing.assistants.pairs_assistant import PairsAssistant

__all__ = [
    "EditingAssistant",
    "EnvAssistant",
    "JsonAssistant",
    "MarkdownAssistant",
    "PairsAssistant",
]

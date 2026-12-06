"""Full-screen views pushed over the editor (git history, side-by-side diff)."""

from .diff_screen import DiffScreen
from .git_log_screen import GitLogScreen

__all__ = ["DiffScreen", "GitLogScreen"]

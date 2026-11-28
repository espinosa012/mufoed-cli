"""Tests for the language registry (openspec change language-registry)."""

from __future__ import annotations

from pathlib import Path

import pytest
from tree_sitter import Language

from vg_notebook.editing.language_detector import LanguageDetector
from vg_notebook.editing.languages import (
    CODE_PAIRS,
    PLAIN_TEXT,
    PROSE_PAIRS,
    REGISTRY,
    support_for_language,
    support_for_path,
)


@pytest.mark.parametrize(
    ("name", "language"),
    [
        ("a.md", "markdown"),
        ("a.py", "python"),
        ("a.json", "json"),
        ("a.toml", "toml"),
        ("a.yaml", "yaml"),
        ("a.yml", "yaml"),
        ("a.html", "html"),
        ("a.css", "css"),
        ("a.js", "javascript"),
        ("a.ts", "typescript"),
        ("a.sh", "bash"),
        ("a.sql", "sql"),
        ("A.MD", "markdown"),
    ],
)
def test_extensions(name: str, language: str):
    assert LanguageDetector.detect_language(Path(name)) == language


@pytest.mark.parametrize("name", [".env", ".env.local", "prod.env"])
def test_env_file_names(name: str):
    assert LanguageDetector.detect_language(Path(name)) == "env"


def test_env_rule_beats_extension():
    assert support_for_path(Path("config.json.env")) is support_for_language("env")


@pytest.mark.parametrize("name", ["datos.xyz", "env", "notes.env.txt", "LICENSE"])
def test_unknown(name: str):
    assert LanguageDetector.detect_language(Path(name)) is None


def test_pairs_per_kind():
    assert support_for_language("markdown").pairs == PROSE_PAIRS
    assert support_for_language(None).pairs == PROSE_PAIRS
    assert support_for_language("") is PLAIN_TEXT
    for code in ("json", "python", "env", "bash"):
        assert support_for_language(code).pairs == CODE_PAIRS
    assert "'" not in PROSE_PAIRS and "'" in CODE_PAIRS


def test_registered_grammars_use_public_api():
    with_grammar = [support for support in REGISTRY if support.grammar is not None]
    assert {support.name for support in with_grammar} == {"env", "markdown"}
    for support in with_grammar:
        assert support.grammar is not None
        assert isinstance(support.grammar(), Language)
        assert support.highlight_query


def test_registry_names_are_unique():
    names = [support.name for support in REGISTRY]
    assert len(names) == len(set(names))

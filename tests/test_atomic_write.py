"""Tests for atomic_write_text (openspec safe-file-operations, D1)."""

from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

import pytest

from vg_notebook.managers import atomic_write as aw
from vg_notebook.managers.atomic_write import atomic_write_text


def _leftovers(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir() if p.name.endswith(".tmp"))


def test_writes_content_without_leftovers(tmp_path: Path):
    target = tmp_path / "a.md"
    atomic_write_text(target, "hola\n")
    assert target.read_text(encoding="utf-8") == "hola\n"
    assert _leftovers(tmp_path) == []


def test_replaces_existing_content(tmp_path: Path):
    target = tmp_path / "a.md"
    target.write_text("viejo", encoding="utf-8")
    atomic_write_text(target, "nuevo")
    assert target.read_text(encoding="utf-8") == "nuevo"


class _Boom(OSError):
    pass


def test_failure_while_writing_keeps_original(tmp_path: Path, monkeypatch):
    target = tmp_path / "a.md"
    target.write_text("original", encoding="utf-8")

    def fail_fsync(fd):
        raise _Boom("disk full")

    monkeypatch.setattr(aw.os, "fsync", fail_fsync)
    with pytest.raises(_Boom):
        atomic_write_text(target, "x" * 10_000)
    assert target.read_text(encoding="utf-8") == "original"
    assert _leftovers(tmp_path) == []


def test_failure_in_replace_keeps_original(tmp_path: Path, monkeypatch):
    target = tmp_path / "a.md"
    target.write_text("original", encoding="utf-8")

    def fail_replace(src, dst):
        raise _Boom("cannot replace")

    monkeypatch.setattr(aw.os, "replace", fail_replace)
    with pytest.raises(_Boom):
        atomic_write_text(target, "nuevo")
    assert target.read_text(encoding="utf-8") == "original"
    assert _leftovers(tmp_path) == []


def test_keeps_permissions(tmp_path: Path):
    target = tmp_path / "script.sh"
    target.write_text("echo hi\n", encoding="utf-8")
    target.chmod(0o755)
    atomic_write_text(target, "echo bye\n")
    assert stat.S_IMODE(target.stat().st_mode) == 0o755


def test_new_file_gets_umask_permissions(tmp_path: Path):
    target = tmp_path / "nuevo.md"
    atomic_write_text(target, "x")
    mask = os.umask(0)
    os.umask(mask)
    assert stat.S_IMODE(target.stat().st_mode) == 0o666 & ~mask


def test_write_through_symlink_keeps_link(tmp_path: Path):
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    real = real_dir / "nota.md"
    real.write_text("antes", encoding="utf-8")
    link = tmp_path / "nota.md"
    link.symlink_to(real)

    atomic_write_text(link, "después")

    assert link.is_symlink()
    assert link.resolve() == real.resolve()
    assert real.read_text(encoding="utf-8") == "después"
    assert _leftovers(tmp_path) == [] and _leftovers(real_dir) == []


def test_newline_empty_keeps_crlf(tmp_path: Path):
    target = tmp_path / "a.csv"
    atomic_write_text(target, "a,b\r\n1,2\r\n", newline="")
    assert target.read_bytes() == b"a,b\r\n1,2\r\n"


def test_falls_back_to_direct_write_when_directory_is_not_writable(tmp_path: Path, monkeypatch):
    target = tmp_path / "a.md"
    target.write_text("original", encoding="utf-8")

    def no_temp(*args, **kwargs):
        raise PermissionError("read-only directory")

    monkeypatch.setattr(tempfile, "mkstemp", no_temp)
    atomic_write_text(target, "nuevo")
    assert target.read_text(encoding="utf-8") == "nuevo"

"""install.sh, run with fake `uv` / `uname` in front of PATH (app-launch spec)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install.sh"

pytestmark = pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX sh")

FAKE_UV = """#!/bin/sh
printf '%s\\n' "$*" >> "$UV_LOG"
"""


class Env:
    def __init__(self, tmp_path: Path, kernel: str = "Darwin", uv: bool = True):
        self.bin = tmp_path / "fakebin"
        self.bin.mkdir()
        self.log = tmp_path / "uv.log"
        self.home = tmp_path / "home"
        self.home.mkdir()
        self._tool("uname", f"#!/bin/sh\necho {kernel}\n")
        if uv:
            self._tool("uv", FAKE_UV)
        # Only the basic tools the script needs, so a real uv / clipboard is never found.
        for name in ("dirname", "grep", "cat", "env"):
            real = shutil.which(name)
            assert real
            (self.bin / name).symlink_to(real)

    def _tool(self, name: str, body: str) -> None:
        path = self.bin / name
        path.write_text(body)
        path.chmod(0o755)

    def run(self, *args: str, script: Path = SCRIPT, **extra: str):
        env = {"PATH": str(self.bin), "HOME": str(self.home), "UV_LOG": str(self.log), **extra}
        sh = shutil.which("sh")
        assert sh
        return subprocess.run(
            [sh, str(script), *args],
            env=env,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            start_new_session=True,  # no controlling terminal: /dev/tty is unavailable
        )

    def uv_calls(self) -> list[str]:
        return self.log.read_text().splitlines() if self.log.exists() else []


def test_installs_local_checkout(tmp_path):
    env = Env(tmp_path)
    result = env.run()
    assert result.returncode == 0, result.stderr
    assert env.uv_calls() == [
        f"tool install --force --python >=3.11 {REPO}",
        "tool update-shell",
    ]
    assert "installing for macos" in result.stdout


def test_editable_and_no_modify_path(tmp_path):
    env = Env(tmp_path)
    result = env.run("--editable", "--no-modify-path")
    assert result.returncode == 0, result.stderr
    assert env.uv_calls() == [f"tool install --force --python >=3.11 --editable {REPO}"]


def test_remote_install_uses_github_archive(tmp_path):
    env = Env(tmp_path)
    copy = tmp_path / "download" / "install.sh"
    copy.parent.mkdir()
    shutil.copy(SCRIPT, copy)
    result = env.run("--ref", "v0.2.0", "--no-modify-path", script=copy)
    assert result.returncode == 0, result.stderr
    assert env.uv_calls() == [
        "tool install --force --python >=3.11 mufoed-cli @ "
        "https://github.com/espinosa012/mufoed-cli/archive/v0.2.0.tar.gz"
    ]


def test_from_overrides_source(tmp_path):
    env = Env(tmp_path)
    result = env.run("--from", "/somewhere/else", "--no-modify-path")
    assert result.returncode == 0, result.stderr
    assert env.uv_calls() == ["tool install --force --python >=3.11 /somewhere/else"]


def test_dry_run_runs_nothing(tmp_path):
    env = Env(tmp_path)
    result = env.run("--dry-run")
    assert result.returncode == 0, result.stderr
    assert env.uv_calls() == []
    assert f"+ uv tool install --force --python >=3.11 {REPO}" in result.stdout


def test_linux_warns_about_clipboard_and_git(tmp_path):
    env = Env(tmp_path, kernel="Linux")
    result = env.run("--no-modify-path")
    assert result.returncode == 0, result.stderr
    assert "installing for linux" in result.stdout
    assert "xclip" in result.stderr
    assert "git is not installed" in result.stderr


def test_wsl_detected_and_warns_without_clip_exe(tmp_path):
    env = Env(tmp_path, kernel="Linux")
    result = env.run("--no-modify-path", WSL_DISTRO_NAME="Ubuntu")
    assert result.returncode == 0, result.stderr
    assert "installing for wsl" in result.stdout
    assert "clip.exe" in result.stderr
    assert "xclip" not in result.stderr


def test_wsl_with_clip_exe_does_not_warn(tmp_path):
    env = Env(tmp_path, kernel="Linux")
    env._tool("clip.exe", "#!/bin/sh\n")
    result = env.run("--no-modify-path", WSL_DISTRO_NAME="Ubuntu")
    assert result.returncode == 0, result.stderr
    assert "clip.exe" not in result.stderr


def test_unsupported_platform_recommends_wsl(tmp_path):
    env = Env(tmp_path, kernel="MINGW64_NT-10.0")
    result = env.run()
    assert result.returncode != 0
    assert "WSL" in result.stderr
    assert env.uv_calls() == []


def test_missing_uv_without_terminal_aborts(tmp_path):
    env = Env(tmp_path, uv=False)
    result = env.run()
    assert result.returncode != 0
    assert "--yes" in result.stderr
    assert "+ " not in result.stdout


def test_missing_uv_found_in_local_bin(tmp_path):
    env = Env(tmp_path, uv=False)
    local_bin = env.home / ".local" / "bin"
    local_bin.mkdir(parents=True)
    (local_bin / "uv").write_text(FAKE_UV)
    (local_bin / "uv").chmod(0o755)
    result = env.run("--no-modify-path")
    assert result.returncode == 0, result.stderr
    assert len(env.uv_calls()) == 1


def test_uninstall_keeps_configuration(tmp_path):
    env = Env(tmp_path)
    result = env.run("--uninstall", MUFOED_CLI_CONFIG_DIR="/cfg/vg")
    assert result.returncode == 0, result.stderr
    assert env.uv_calls() == ["tool uninstall mufoed-cli"]
    assert "/cfg/vg" in result.stdout


def test_help_and_unknown_option(tmp_path):
    env = Env(tmp_path)
    assert env.run("--help").stdout.startswith("usage: sh install.sh")
    bad = env.run("--nope")
    assert bad.returncode != 0
    assert "unknown option" in bad.stderr
    assert env.uv_calls() == []


def test_script_parses_with_dash_when_available():
    dash = shutil.which("dash")
    if dash is None:
        pytest.skip("dash not installed")
    assert subprocess.run([dash, "-n", str(SCRIPT)]).returncode == 0


def test_script_is_executable():
    assert os.access(SCRIPT, os.X_OK)

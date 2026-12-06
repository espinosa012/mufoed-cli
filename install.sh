#!/bin/sh
# Install (or uninstall) the mufoed-cli terminal command on macOS, Linux and WSL.
#
#   sh install.sh                 # from a checkout: installs that checkout
#   curl -LsSf https://raw.githubusercontent.com/espinosa012/mufoed-cli/main/install.sh | sh
#   sh install.sh --uninstall
#
# The command is installed for the current user with `uv tool install` (no sudo).
# Run `sh install.sh --help` for every option.
set -eu

REPO_URL="https://github.com/espinosa012/mufoed-cli"
UV_INSTALLER_URL="https://astral.sh/uv/install.sh"
PACKAGE="mufoed-cli"
PYTHON_SPEC=">=3.11"

ACTION="install"
ASSUME_YES=0
DRY_RUN=0
EDITABLE=0
MODIFY_PATH=1
REF="main"
SOURCE=""

usage() {
    cat <<EOF
usage: sh install.sh [options]

Installs the mufoed-cli command for the current user (macOS, Linux, WSL).

  --uninstall        remove the command (your settings are kept)
  --ref REF          branch or tag to install when not run from a checkout (default: main)
  --from SOURCE      install from this path or URL instead
  --editable         link a local checkout instead of copying it (for development)
  --no-modify-path   do not add uv's bin folder to your shell PATH
  -y, --yes          answer yes to every question (needed to install uv without a terminal)
  --dry-run          print the commands instead of running them
  -h, --help         show this help
EOF
}

say() { printf '%s\n' "mufoed-cli: $*"; }
warn() { printf '%s\n' "mufoed-cli: warning: $*" >&2; }
die() {
    printf '%s\n' "mufoed-cli: error: $*" >&2
    exit 1
}
has() { command -v "$1" >/dev/null 2>&1; }

run() {
    printf '+ %s\n' "$*"
    if [ "$DRY_RUN" -eq 0 ]; then
        "$@"
    fi
}

# Ask a yes/no question on the terminal (stdin is the script itself under `curl | sh`).
confirm() {
    if [ "$ASSUME_YES" -eq 1 ]; then
        return 0
    fi
    if ! { : </dev/tty; } 2>/dev/null; then
        return 2
    fi
    printf '%s [y/N] ' "$1" >/dev/tty
    read -r answer </dev/tty || answer=""
    case "$answer" in
    y | Y | yes | YES | s | S | si | sí) return 0 ;;
    *) return 1 ;;
    esac
}

while [ $# -gt 0 ]; do
    case "$1" in
    --uninstall) ACTION="uninstall" ;;
    --ref)
        [ $# -ge 2 ] || die "--ref needs a value"
        REF="$2"
        shift
        ;;
    --ref=*) REF="${1#--ref=}" ;;
    --from)
        [ $# -ge 2 ] || die "--from needs a value"
        SOURCE="$2"
        shift
        ;;
    --from=*) SOURCE="${1#--from=}" ;;
    --editable) EDITABLE=1 ;;
    --no-modify-path) MODIFY_PATH=0 ;;
    -y | --yes) ASSUME_YES=1 ;;
    --dry-run) DRY_RUN=1 ;;
    -h | --help)
        usage
        exit 0
        ;;
    *) die "unknown option: $1 (see --help)" ;;
    esac
    shift
done

# --- Platform ---------------------------------------------------------------

detect_platform() {
    kernel="$(uname -s 2>/dev/null || echo unknown)"
    case "$kernel" in
    Darwin) PLATFORM="macos" ;;
    Linux)
        PLATFORM="linux"
        if [ -n "${WSL_DISTRO_NAME:-}" ] || [ -n "${WSL_INTEROP:-}" ]; then
            PLATFORM="wsl"
        elif [ -r /proc/version ] && grep -qi microsoft /proc/version 2>/dev/null; then
            PLATFORM="wsl"
        fi
        ;;
    MINGW* | MSYS* | CYGWIN* | Windows_NT)
        die "native Windows is not supported; install WSL (wsl --install) and run this script inside it"
        ;;
    *) die "unsupported system: $kernel (supported: macOS, Linux, WSL)" ;;
    esac
}

# --- uv ---------------------------------------------------------------------

add_uv_dirs_to_path() {
    # Where the official installer puts uv.
    for dir in "${XDG_BIN_HOME:-}" "$HOME/.local/bin" "$HOME/.cargo/bin"; do
        if [ -n "$dir" ] && [ -x "$dir/uv" ]; then
            PATH="$dir:$PATH"
            export PATH
            return
        fi
    done
}

ensure_uv() {
    if has uv; then
        return
    fi
    add_uv_dirs_to_path
    if has uv; then
        return
    fi
    if [ "$ACTION" = "uninstall" ]; then
        die "uv is not installed, so mufoed-cli cannot be installed with it either"
    fi
    say "uv (https://docs.astral.sh/uv/) is needed to install mufoed-cli and is not installed."
    status=0
    confirm "Install uv now with its official installer ($UV_INSTALLER_URL)?" || status=$?
    if [ "$status" -eq 2 ]; then
        die "uv is missing and there is no terminal to ask; install it first (curl -LsSf $UV_INSTALLER_URL | sh) or pass --yes"
    elif [ "$status" -ne 0 ]; then
        die "uv is required; install it from https://docs.astral.sh/uv/ and run this script again"
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
        printf '+ %s\n' "download $UV_INSTALLER_URL | sh"
        return
    fi
    if has curl; then
        curl -LsSf "$UV_INSTALLER_URL" | env UV_NO_MODIFY_PATH=1 sh
    elif has wget; then
        wget -qO- "$UV_INSTALLER_URL" | env UV_NO_MODIFY_PATH=1 sh
    else
        die "neither curl nor wget is available to download uv"
    fi
    add_uv_dirs_to_path
    has uv || die "uv was installed but is not in PATH; open a new terminal and run this script again"
}

# --- Source -----------------------------------------------------------------

script_dir() {
    case "$0" in
    */*) (cd "$(dirname "$0")" 2>/dev/null && pwd) || true ;;
    *) [ -f "$0" ] && pwd || true ;;
    esac
}

resolve_source() {
    if [ -n "$SOURCE" ]; then
        return
    fi
    dir="$(script_dir)"
    if [ -n "$dir" ] && [ -f "$dir/pyproject.toml" ] &&
        grep -q '^name = "mufoed-cli"' "$dir/pyproject.toml"; then
        SOURCE="$dir"
    else
        [ "$EDITABLE" -eq 0 ] || die "--editable needs a local checkout (run the script from it or pass --from PATH)"
        SOURCE="$PACKAGE @ $REPO_URL/archive/$REF.tar.gz"
    fi
}

# --- Optional tools ---------------------------------------------------------

check_optional_tools() {
    case "$PLATFORM" in
    linux)
        if ! has wl-copy && ! has xclip && ! has xsel; then
            warn "no clipboard tool found: install wl-clipboard (Wayland), xclip or xsel to copy and paste"
        fi
        ;;
    wsl)
        if ! has clip.exe && ! has powershell.exe; then
            warn "clip.exe / powershell.exe are not reachable from WSL: copy and paste will not work (check that Windows interop is enabled)"
        fi
        ;;
    esac
    if ! has git; then
        warn "git is not installed: the git features (status, commit, history) will be off"
    fi
}

# --- Actions ----------------------------------------------------------------

do_install() {
    resolve_source
    say "installing for $PLATFORM from $SOURCE"
    if [ "$EDITABLE" -eq 1 ]; then
        run uv tool install --force --python "$PYTHON_SPEC" --editable "$SOURCE"
    else
        run uv tool install --force --python "$PYTHON_SPEC" "$SOURCE" ||
            die "installation failed; if you have no network access to GitHub, clone $REPO_URL and run 'sh install.sh' inside it"
    fi
    if [ "$MODIFY_PATH" -eq 1 ]; then
        run uv tool update-shell || warn "could not update your shell PATH; add \"$(uv tool dir --bin 2>/dev/null || echo ~/.local/bin)\" yourself"
    fi
    check_optional_tools
    say "done. Open a new terminal and run: mufoed-cli [folder-or-file]"
}

do_uninstall() {
    run uv tool uninstall "$PACKAGE"
    say "removed. Your settings stay in ${MUFOED_CLI_CONFIG_DIR:-${XDG_CONFIG_HOME:-~/.config}/mufoed-cli} (delete it by hand if you want)"
}

detect_platform
ensure_uv
if [ "$ACTION" = "uninstall" ]; then
    do_uninstall
else
    do_install
fi

#!/usr/bin/env bash
# docket-cli installer — git-clone or curl install.
#
# Usage (from a cloned repo):
#   ./install.sh [--prefix /usr/local]
#
# Usage (one-liner, pinned to a release tag):
#   curl -fsSL https://raw.githubusercontent.com/yielab/docket/v<version>/install.sh \
#     | DOCKET_VERSION=<version> bash
#
# Homebrew (macOS/Linux):
#   brew tap yielab/docket-cli https://github.com/yielab/docket
#   brew trust yielab/docket-cli      # Homebrew 7: a third-party tap loads only once trusted
#   brew install docket-cli

set -euo pipefail

# Everything below runs inside main(), called on the last line. Bash reads a
# piped script as it arrives; a download cut off mid-file therefore ends in a
# syntax error before main() is ever called, never in a half-executed install.

DOWNLOAD_DIR=""
NEW_VENV=""
cleanup() {
  [[ -z "$DOWNLOAD_DIR" ]] || rm -rf "$DOWNLOAD_DIR"
  [[ -z "$NEW_VENV" ]] || rm -rf "$NEW_VENV"
}
trap cleanup EXIT
trap 'exit 1' INT TERM

main() {
  local PREFIX="${DOCKET_PREFIX:-${HOME}/.local}"
  local DOCKET_VERSION="${DOCKET_VERSION:-0.3.0-beta.1}"
  [[ "${1:-}" == "--prefix" ]] && { PREFIX="${2:?--prefix requires a path}"; shift 2; }

  local BIN_DIR="${PREFIX}/bin"

  # Resolve the repo root (works from clone or from piped curl)
  local SCRIPT_DIR
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-./install.sh}")" && pwd 2>/dev/null)" || SCRIPT_DIR="$PWD"

  # ── Preflight ──
  # Bash 3.2 is the floor because that is what macOS still ships, and nothing
  # below needs more: no associative arrays, no `mapfile`, no `${var,,}`. The
  # 4.0 floor this replaced was left over from the Bash lib/ that M6 removed,
  # and it refused the default macOS interpreter for the documented
  # `curl ... | bash` install.
  if [[ "${BASH_VERSINFO[0]}" -lt 3 || ( "${BASH_VERSINFO[0]}" -eq 3 && "${BASH_VERSINFO[1]}" -lt 2 ) ]]; then
    echo "Error: Bash 3.2+ required (found ${BASH_VERSION})."
    exit 1
  fi
  command -v python3 >/dev/null 2>&1 || { echo "Error: python3 is required."; exit 1; }

  # Python 3.11+ is required by the docket package (pyproject requires-python >=3.11).
  if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    echo "Error: Python 3.11+ is required (found $(python3 -V 2>&1))."
    exit 1
  fi

  # When piped from curl, download the tarball instead
  if [[ ! -f "${SCRIPT_DIR}/bin/docket" ]]; then
    command -v curl >/dev/null 2>&1 || { echo "Error: curl is required for remote install."; exit 1; }
    DOWNLOAD_DIR="$(mktemp -d)"
    local release="docket-v${DOCKET_VERSION}.tar.gz"
    local release_url="https://github.com/yielab/docket/releases/download/v${DOCKET_VERSION}/${release}"
    local archive="${DOWNLOAD_DIR}/${release}"
    local checksum="${archive}.sha256"
    local expected_sha actual_sha
    echo "Downloading docket-cli v${DOCKET_VERSION}..."
    curl -fsSL "$release_url" -o "$archive"
    curl -fsSL "${release_url}.sha256" -o "$checksum"
    expected_sha=$(awk 'NR == 1 {print $1}' "$checksum")
    if command -v sha256sum >/dev/null 2>&1; then
      actual_sha=$(sha256sum "$archive" | awk '{print $1}')
    elif command -v shasum >/dev/null 2>&1; then
      actual_sha=$(shasum -a 256 "$archive" | awk '{print $1}')
    else
      echo "Error: sha256sum or shasum is required to verify the release checksum."
      exit 1
    fi
    if [[ ! "$expected_sha" =~ ^[0-9a-fA-F]{64}$ || "$actual_sha" != "$expected_sha" ]]; then
      echo "Error: release checksum verification failed; refusing to extract ${release}."
      exit 1
    fi
    echo "✓ Release checksum verified."
    tar -xzf "$archive" -C "$DOWNLOAD_DIR" --strip-components=1
    SCRIPT_DIR="$DOWNLOAD_DIR"
  fi

  echo ""
  echo "Installing docket to ${PREFIX}..."

  # docket is a Python package behind a thin launcher. Install the package into a
  # dedicated venv — isolated, and avoids PEP 668 "externally-managed-environment"
  # errors common on Homebrew/Debian Python — then generate a launcher that execs
  # that venv's interpreter via `python -m docket` (so aliases/--version, handled
  # in docket.__main__, work). The Bash lib/ was removed at the M6 cutover.
  #
  # The new venv is built beside the current one and swapped in only once it
  # answers `--version`, so a failed or interrupted install leaves the previous
  # docket (and a running service's interpreter) untouched.
  local VENV_DIR="${PREFIX}/lib/docket/venv"
  local OLD_VENV="${VENV_DIR}.old"
  NEW_VENV="${VENV_DIR}.new"
  mkdir -p "$BIN_DIR" "$(dirname "$VENV_DIR")"

  echo "→ Creating Python venv at ${NEW_VENV} ..."
  rm -rf "$NEW_VENV"
  python3 -m venv "$NEW_VENV"
  if ! "$NEW_VENV/bin/python" -m pip install --quiet --upgrade pip >/dev/null 2>&1; then
    echo "Warning: could not upgrade pip (network?); continuing with the venv's bundled pip." >&2
  fi

  # A release tarball carries constraints.txt (the locked dependency versions of
  # that release); a plain git clone does not, and resolves the floors in pyproject.
  local constraint_args=()
  if [[ -f "${SCRIPT_DIR}/constraints.txt" ]]; then
    constraint_args=(-c "${SCRIPT_DIR}/constraints.txt")
  fi

  echo "→ Installing the docket package ..."
  if ! "$NEW_VENV/bin/python" -m pip install --quiet ${constraint_args[@]+"${constraint_args[@]}"} "${SCRIPT_DIR}"; then
    echo "Error: failed to install the docket Python package into the venv; the previous install is unchanged."
    exit 1
  fi
  "$NEW_VENV/bin/python" -m docket --version >/dev/null 2>&1 \
    || { echo "Error: the new docket does not answer --version; the previous install is unchanged."; exit 1; }

  rm -rf "$OLD_VENV"
  [[ ! -e "$VENV_DIR" ]] || mv "$VENV_DIR" "$OLD_VENV"
  if ! mv "$NEW_VENV" "$VENV_DIR"; then
    [[ ! -e "$OLD_VENV" ]] || mv "$OLD_VENV" "$VENV_DIR"
    echo "Error: could not move the new venv into place; the previous install is unchanged."
    exit 1
  fi
  rm -rf "$OLD_VENV"
  # A venv's console scripts name the interpreter by path; point them at the final location.
  "$VENV_DIR/bin/python" - "$NEW_VENV" "$VENV_DIR" <<'PY'
import pathlib, sys
old, new = sys.argv[1:3]
for script in pathlib.Path(new, "bin").iterdir():
    try:
        text = script.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    if text.startswith("#!") and old in text.split("\n", 1)[0] and script.is_file():
        script.write_text(text.replace(old, new, 1), encoding="utf-8")
PY

  echo "→ Writing launcher ${BIN_DIR}/docket ..."
  cat > "$BIN_DIR/docket" <<LAUNCHER
#!/usr/bin/env bash
# docket launcher — execs the packaged CLI in its dedicated venv.
exec "${VENV_DIR}/bin/python" -m docket "\$@"
LAUNCHER
  chmod 755 "$BIN_DIR/docket"

  echo ""
  echo "✓ Installation complete."
  echo ""
  echo "  Binary:  $BIN_DIR/docket"
  echo "  Venv:    $VENV_DIR"
  echo "  Version: $("$BIN_DIR/docket" --version 2>/dev/null || echo 'n/a')"
  echo ""

  local sandbox_line
  sandbox_line="$("$BIN_DIR/docket" setup sandbox --json 2>/dev/null \
    | "$VENV_DIR/bin/python" -c 'import json, sys; print(json.load(sys.stdin)["line"])' 2>/dev/null)" \
    || sandbox_line=""
  if [[ -n "$sandbox_line" ]]; then
    echo "  $sandbox_line"
    echo ""
  fi

  # A service started before this install still runs the old code in memory.
  local service_up
  service_up="$("$BIN_DIR/docket" setup --json 2>/dev/null \
    | "$VENV_DIR/bin/python" -c 'import json, sys; print("yes" if any(p["name"] == "background service" and p["ok"] for p in json.load(sys.stdin)["pieces"]) else "")' 2>/dev/null \
    || true)"
  if [[ "$service_up" == "yes" ]]; then
    echo "The docket service is running the previous version. Restart it with the"
    echo "flags you started it with (docket stop forgets them):"
    echo "  docket stop && docket start [your flags]"
    echo ""
  fi

  if [[ ":$PATH:" != *":${BIN_DIR}:"* ]]; then
    echo "Add ${BIN_DIR} to your PATH (if not already):"
    echo "  echo 'export PATH=\"${BIN_DIR}:\$PATH\"' >> ~/.bashrc  # or ~/.zshrc"
    echo ""
  fi

  echo "Next steps:"
  echo "  docket setup     — connect a model endpoint and check this machine"
  echo "  docket init      — run inside a codebase: creates its team, a pod of agents"
  echo "  docket pod add   — add members of a role to the current pod"
  echo ""
  echo "Optional — shell completions:"
  echo "  bash:  echo 'eval \"\$(docket setup shell bash)\"' >> ~/.bashrc"
  echo "  zsh:   echo 'eval \"\$(docket setup shell zsh)\"' >> ~/.zshrc"
  echo ""
}

main "$@"

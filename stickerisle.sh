#!/usr/bin/env bash
# ==============================================================================
# Project:  StickerIsle (stickerisle.sh)
# Version:  1.3
# Author:   ENDURE (@iendure) — Fernando José Caicedo Albarello
# Website:  https://endure.digital
# GitHub:   https://github.com/iendure
# YouTube:  https://www.youtube.com/@endure.digital
# License:  MIT / ENDURE Open Tooling
#
# Purpose:  Lightweight CLI/TUI wrapper to launch stickerisle.py cleanly across
#           Linux shells (Arch Linux, Debian/Ubuntu, Fedora, etc.) with
#           environment checks, optional pre-selected scale factor / paths,
#           and zero boilerplate.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY_ENGINE="${SCRIPT_DIR}/stickerisle.py"

C_RESET="\033[0m"
C_BOLD="\033[1m"
C_MINT="\033[38;2;0;224;175m"
C_CYAN="\033[36m"
C_GREEN="\033[32m"
C_YELLOW="\033[33m"
C_RED="\033[31m"

hdr()  { printf "\n%b%b▶ %s%b\n" "$C_BOLD" "$C_MINT" "$*" "$C_RESET"; }
ok()   { printf "%b✔ %s%b\n" "$C_GREEN" "$*" "$C_RESET"; }
info() { printf "%bℹ %s%b\n" "$C_CYAN" "$*" "$C_RESET"; }
warn() { printf "%b⚠ %s%b\n" "$C_YELLOW" "$*" "$C_RESET"; }
err()  { printf "%b✖ %s%b\n" "$C_RED" "$*" "$C_RESET" >&2; }

show_help() {
  cat <<'HELP_EOF'
StickerIsle v1.3 — Interactive Sticker Sheet & Grid Extractor Wrapper
Author: ENDURE (@iendure) — Fernando José Caicedo Albarello | https://endure.digital

Usage:
  ./stickerisle.sh [OPTIONS]

Options:
  -i, --input <dir|file>     Input directory or sticker grid image file
  -o, --output <dir>         Output directory for exported stickers
  -s, --scale <factor>       Scale factor (e.g., 1.0, 1.5, 0.6; > 0)
  -g, --grid <WxH>           Optional explicit grid hint (e.g., 4x4, 3x5)
  -p, --padding <px>         Optional inner crop margin/trim padding in px
  -y, --yes                  Non-interactive / auto-confirm mode
  -h, --help                 Show this help message and exit

Examples:
  ./stickerisle.sh
  ./stickerisle.sh --scale 1.5
  ./stickerisle.sh -i ./grids -o ./stickers_out -s 0.6

HELP_EOF
}

EXTRA_ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      show_help
      exit 0
      ;;
    -i|--input|-o|--output|-s|--scale|-g|--grid|-p|--padding)
      if [[ $# -lt 2 ]]; then
        err "Missing value for option $1"
        exit 1
      fi
      EXTRA_ARGS+=("$1" "$2")
      shift 2
      ;;
    -y|--yes)
      EXTRA_ARGS+=("$1")
      shift
      ;;
    *)
      EXTRA_ARGS+=("$1")
      shift
      ;;
  esac
done

hdr "StickerIsle v1.3 — ENDURE (@iendure)"

if [[ ! -f "$PY_ENGINE" ]]; then
  err "Could not find stickerisle.py at: $PY_ENGINE"
  exit 1
fi

PYTHON_BIN=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done

if [[ -z "$PYTHON_BIN" ]]; then
  err "Neither 'python3' nor 'python' was found in PATH."
  info "Install Python 3.10+ and Pillow (e.g., sudo pacman -S --needed python python-pillow)"
  exit 1
fi

if ! "$PYTHON_BIN" -c "import PIL" >/dev/null 2>&1; then
  err "Missing required Python library 'Pillow' (PIL)."
  info "Arch Linux: sudo pacman -S --needed python python-pillow"
  info "Debian/Ubuntu: sudo apt install -y python3-pil"
  info "Fedora: sudo dnf install -y python3-pillow"
  exit 1
fi

ok "Python runtime detected: $PYTHON_BIN (Pillow available)"

exec "$PYTHON_BIN" "$PY_ENGINE" "${EXTRA_ARGS[@]}"

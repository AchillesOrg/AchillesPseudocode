#!/usr/bin/env sh
set -eu

REPO="AchillesOrg/AchillesPseudocode"
INSTALL_DIR="${INSTALL_DIR:-$HOME/.local/bin}"
VENV_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/achilles-pseudocode-venv"
REPO_URL="https://hub.mandrusia.tech/$REPO.git"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

echo "Cloning $REPO..."
git clone --depth 1 "$REPO_URL" "$TMP_DIR/repo" >/dev/null 2>&1

echo "Installing AchillesPseudocode into $VENV_DIR..."
rm -rf "$VENV_DIR"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --quiet --no-build-isolation "$TMP_DIR/repo" || \
  "$VENV_DIR/bin/pip" install --quiet "$TMP_DIR/repo"

mkdir -p "$INSTALL_DIR"
ln -sf "$VENV_DIR/bin/ka-pseudo" "$INSTALL_DIR/ka-pseudo"
ln -sf "$VENV_DIR/bin/apsc" "$INSTALL_DIR/apsc"

echo "Installed ka-pseudo, apsc to $INSTALL_DIR"
case ":${PATH}:" in
  *":$INSTALL_DIR:"*) ;;
  *)
    echo ""
    echo "Add $INSTALL_DIR to your PATH:"
    echo "  export PATH=\"$INSTALL_DIR:\$PATH\""
    ;;
esac

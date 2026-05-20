#!/usr/bin/env bash
# Bundle video-clip-tool for distribution (zip + checksum).
# Produces a clean archive suitable for sharing; excludes venv, data, and local config.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

NAME="video-clip-tool"
DIST_DIR="$ROOT/dist"

version() {
  grep -E '^version[[:space:]]*=[[:space:]]*' pyproject.toml \
    | head -1 \
    | sed -E 's/.*"([^"]+)".*/\1/'
}

VERSION="$(version)"
ARCHIVE="${NAME}-${VERSION}"
STAGING="$(mktemp -d "${TMPDIR:-/tmp}/${ARCHIVE}.XXXXXX")"
cleanup() { rm -rf "$STAGING"; }
trap cleanup EXIT

bundle_dir="$STAGING/$ARCHIVE"
mkdir -p "$bundle_dir"

copy_tree() {
  local src="$1"
  local dest="$2"
  mkdir -p "$dest"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a \
      --exclude='__pycache__/' \
      --exclude='*.py[cod]' \
      --exclude='.DS_Store' \
      "$src/" "$dest/"
  else
    cp -R "$src/." "$dest/"
    find "$dest" -type d -name '__pycache__' -prune -exec rm -rf {} + 2>/dev/null || true
    find "$dest" -name '*.pyc' -delete 2>/dev/null || true
    find "$dest" -name '.DS_Store' -delete 2>/dev/null || true
  fi
}

echo "Bundling ${ARCHIVE}..."

for file in README.md pyproject.toml config.example.yaml .gitignore; do
  if [[ -f "$file" ]]; then
    cp "$file" "$bundle_dir/"
  fi
done

copy_tree src "$bundle_dir/src"

mkdir -p "$DIST_DIR"
ZIP_PATH="$DIST_DIR/${ARCHIVE}.zip"
rm -f "$ZIP_PATH"

if command -v zip >/dev/null 2>&1; then
  (cd "$STAGING" && zip -rq "$ZIP_PATH" "$ARCHIVE")
else
  echo "error: 'zip' is required (install via brew install zip or your package manager)" >&2
  exit 1
fi

if command -v shasum >/dev/null 2>&1; then
  shasum -a 256 "$ZIP_PATH" | tee "$ZIP_PATH.sha256"
elif command -v sha256sum >/dev/null 2>&1; then
  sha256sum "$ZIP_PATH" | tee "$ZIP_PATH.sha256"
fi

BYTES="$(wc -c <"$ZIP_PATH" | tr -d ' ')"
echo ""
echo "Created: $ZIP_PATH (${BYTES} bytes)"
echo "Unzip and follow README.md (pip install -e ., cp config.example.yaml config.yaml)."

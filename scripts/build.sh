#!/usr/bin/env bash
# Build a standalone Cognitive Data Arcade executable with Nuitka.
#
# Usage:
#   bash scripts/build.sh                   # builds for the host platform
#   bash scripts/build.sh --output-dir dist # override output directory
#
# Prerequisites:
#   uv add --dev nuitka        (one-time)
#   A C compiler: gcc / clang / MSVC
#
# Output:
#   dist/CognitiveDataArcade[.exe]   — the standalone executable
#
# Distribution:
#   The executable is one self-contained file. Fonts, badges and the daily-challenge
#   questions are bundled inside it (--include-data-dir and --include-package-data);
#   nothing has to be copied next to it.
#
# Verify:
#   dist/CognitiveDataArcade --self-check   # prints a report, exits 0 if every file loads
#
# User data (profile.json, generated CSVs) is written to ~/.cognitive_data_arcade
# and never inside the assets/ directory.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${1:---output-dir}"
if [[ "$OUTPUT_DIR" == "--output-dir" ]]; then
    # No argument supplied: default to dist/
    OUTPUT_DIR="$REPO_ROOT/dist"
fi

mkdir -p "$OUTPUT_DIR"

echo "Building Cognitive Data Arcade → $OUTPUT_DIR"
echo "Repository root: $REPO_ROOT"

# Install nuitka into the project venv if not already present
uv run --with nuitka python -c "import nuitka" 2>/dev/null \
    || uv add --dev nuitka

uv run python -m nuitka \
    --onefile \
    --output-dir="$OUTPUT_DIR" \
    --output-filename=CognitiveDataArcade \
    --follow-imports \
    --include-package=cognitive_data_arcade \
    --include-package=pygame \
    --include-package=pandas \
    --include-package=matplotlib \
    --include-package=numpy \
    --include-package=sklearn \
    --include-package=scipy \
    --nofollow-import-to=tkinter \
    --include-data-dir="$REPO_ROOT/assets=assets" \
    --include-package-data=cognitive_data_arcade \
    --assume-yes-for-downloads \
    -o "$OUTPUT_DIR/CognitiveDataArcade" \
    src/cognitive_data_arcade/__main__.py

echo ""
echo "Build complete: $OUTPUT_DIR/CognitiveDataArcade"
echo ""
echo "The executable is self-contained; distribute just this one file."
echo ""
echo "Verify that it finds every bundled file:"
echo "  \"$OUTPUT_DIR/CognitiveDataArcade\" --self-check"

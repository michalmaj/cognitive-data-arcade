#!/usr/bin/env bash
# Build a standalone Cognitive Data Arcade executable with Nuitka.
#
# Usage:
#   bash scripts/build.sh                   # builds for the host platform
#   bash scripts/build.sh --output-dir dist # override output directory
#
# Prerequisites:
#   uv (Nuitka 4.4.4 is fetched by `uv run --with`, the same version CI pins)
#   A C compiler: gcc / clang / MSVC
#
# Output (the same per-OS packaging as .github/workflows/release.yml):
#   macOS    dist/CognitiveDataArcade.app and dist/CognitiveDataArcade-macos.zip
#            (an app bundle: double-click, no Terminal window)
#   Windows  dist/CognitiveDataArcade.exe (no console window unless run from one)
#   Linux    dist/CognitiveDataArcade
#
# Distribution:
#   Fonts, badges and the daily-challenge questions are bundled inside the build
#   (--include-data-dir and --include-package-data); nothing has to be copied next
#   to it. On macOS distribute the zip: ditto keeps the bundle's signature intact.
#
# Verify:
#   run the built binary with --self-check (the script prints the exact command);
#   it prints a report and exits 0 if every file loads.
#
# User data (profile.json, generated CSVs) is written to ~/.cognitive_data_arcade
# and never inside the build.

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

case "$(uname -s)" in
    Darwin)
        MODE_FLAGS=(--mode=app --output-folder-name=CognitiveDataArcade --macos-app-name="Cognitive Data Arcade"
            --macos-signed-app-name=io.github.michalmaj.cognitive-data-arcade)
        RESULT="$OUTPUT_DIR/CognitiveDataArcade.app"
        CHECK="$RESULT/Contents/MacOS/CognitiveDataArcade"
        ;;
    MINGW* | MSYS* | CYGWIN*)
        MODE_FLAGS=(--mode=onefile --windows-console-mode=attach)
        RESULT="$OUTPUT_DIR/CognitiveDataArcade.exe"
        CHECK="$RESULT"
        ;;
    *)
        MODE_FLAGS=(--mode=onefile)
        RESULT="$OUTPUT_DIR/CognitiveDataArcade"
        CHECK="$RESULT"
        ;;
esac

uv run --with "nuitka==4.4.4" python -m nuitka \
    "${MODE_FLAGS[@]}" \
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
    src/cognitive_data_arcade/__main__.py

if [[ "$(uname -s)" == "Darwin" ]]; then
    rm -f "$OUTPUT_DIR/CognitiveDataArcade-macos.zip"
    ditto -c -k --keepParent "$RESULT" "$OUTPUT_DIR/CognitiveDataArcade-macos.zip"
    echo "Zipped for distribution: $OUTPUT_DIR/CognitiveDataArcade-macos.zip"
fi

echo ""
echo "Build complete: $RESULT"
echo ""
echo "Verify that it finds every bundled file:"
echo "  \"$CHECK\" --self-check"

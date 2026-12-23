#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
  echo "Usage: $0 <app_dir> <tex_filename> <output_pdf_filename> [expected_pages]" >&2
  exit 1
fi

APP_DIR="$1"
TEX_FILE="$2"
OUT_PDF="$3"
EXPECTED_PAGES="${4:-1}"

if ! command -v latexmk >/dev/null 2>&1; then
  echo "Error: latexmk is not installed." >&2
  exit 2
fi

if ! command -v xelatex >/dev/null 2>&1; then
  echo "Error: xelatex is not installed." >&2
  exit 2
fi

cd "$APP_DIR"
mkdir -p artifacts/build

latexmk -xelatex -interaction=nonstopmode -outdir=artifacts/build "$TEX_FILE"

BASE_NAME="${TEX_FILE%.tex}"
LOG_FILE="artifacts/build/${BASE_NAME}.log"
BUILT_PDF="artifacts/build/${BASE_NAME}.pdf"

if [ ! -f "$BUILT_PDF" ]; then
  echo "Error: Built PDF not found at $BUILT_PDF" >&2
  exit 3
fi

if [ "$EXPECTED_PAGES" != "any" ]; then
  if ! grep -q "Output written on .* (${EXPECTED_PAGES} page" "$LOG_FILE"; then
    echo "Error: Page count assertion failed (expected ${EXPECTED_PAGES} page(s))." >&2
    grep "Output written on" "$LOG_FILE" >&2 || true
    exit 4
  fi
fi

if command -v sips >/dev/null 2>&1; then
  sips -s format png --resampleWidth 1200 "$BUILT_PDF" --out /tmp/cv_check.png >/dev/null
  echo "Rendered preview: /tmp/cv_check.png"
fi

cp "$BUILT_PDF" "$OUT_PDF"
echo "Built PDF copied to: ${APP_DIR}/${OUT_PDF}"

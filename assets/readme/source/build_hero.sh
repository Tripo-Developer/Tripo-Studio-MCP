#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SOURCE_DIR/../../.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# 1. Render deterministic SVG layout at 2x retina (2400x760)
resvg --width 2400 --height 760 "$SOURCE_DIR/hero-layout.svg" "$TMP_DIR/hero-base.png"

# 2. Feather the 3D logo subject so it blends smoothly onto #0B0C0E
magick -size 1024x1024 xc:black -fill white -draw "roundrectangle 72,72 952,952 140,140" -blur 0x45 "$TMP_DIR/box-mask.png"
magick "$SOURCE_DIR/hero-subject.png" -level 4%,99% "$TMP_DIR/box-mask.png" -alpha off -compose CopyOpacity -composite -resize 680x680 "$TMP_DIR/subject-feathered.png"

# 3. Prepare official Tripo logo lockup (108x108 inside the 112x112 rounded frame at x=104,y=96)
magick "$REPO_ROOT/assets/logo.png" -resize 108x108 "$TMP_DIR/logo-108.png"

# 4. Composite layers and write optimized hero.png
magick "$TMP_DIR/hero-base.png" \
  "$TMP_DIR/subject-feathered.png" -geometry +1528+56 -compose Over -composite \
  "$TMP_DIR/logo-108.png" -geometry +106+98 -compose Over -composite \
  -strip -define png:compression-level=9 "$REPO_ROOT/assets/readme/hero.png"

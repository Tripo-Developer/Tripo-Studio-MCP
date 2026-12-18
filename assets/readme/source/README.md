# README Hero Source Assets

This directory holds the editable sources used to build `assets/readme/hero.png`.

## Files

- `hero-layout.svg` — Deterministic `1200x380` SVG layout (rendered at 2x retina `2400x760`).
- `hero-subject.png` — `1024x1024` 3D wireframe-to-PBR render derived from `assets/logo.png`.
- `hero-prompt.txt` — Generation prompt used for `hero-subject.png`.
- `build_hero.sh` — Reproducible compositing script for `assets/readme/hero.png`.

## Rebuild `assets/readme/hero.png`

Requires `resvg` and ImageMagick (`magick`), plus system sans-serif and monospace fonts:

```sh
./assets/readme/source/build_hero.sh
```

Layer coordinates (2x retina `2400x760` canvas):
- Official `assets/logo.png`: resized to `108x108`, placed at `+106+98` inside the `112x112` framed slot at `(104, 96)`.
- Feathered `hero-subject.png`: black point matched (`-level 4%,99%`), soft rounded-box alpha edge mask (`blur 0x45`), resized to `680x680`, placed at `+1528+56`.

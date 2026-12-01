# Playbook: 3D Print Figurine & Multi-Part Miniature

```text
Single-Piece Print: [Ref / Prompt] -> (1) HD Detailed (Untextured) -> (4) Export STL / 3MF -> [Slicer Inspection]
Multi-Part Print:   [Ref / Prompt] -> (1) HD Detailed (Untextured) -> (2) Auto-Segment -> (3) AI Part Completion (opt.) -> (4) Export 3MF -> [Slicer Inspection]
```

## Quick Overview

- **Best for:** Tabletop miniatures, figurines, pet busts, and multi-part 3D prints exported as `.3mf` or `.stl` (geometry-only—zero wasted UV/PBR/rig credits).
- **Skip if:** You need textured game models ([Game Character Low-Poly](game-character-lowpoly.md)) or film renders ([Film & Hero High-Detail](film-hero-highdetail.md)).
- **Typical stages:** 2 stages for single solid print (`HD untextured -> Export STL/3MF`); 3–4 stages when automatic segmentation and optional AI part completion are requested.

## Goal & Exclusions

Produce high-detail untextured geometry—optionally split via automatic segmentation and completed via AI part completion—exported as `3mf` or `stl` for slicer preparation (Bambu Studio, PrusaSlicer, Chitubox).
- **Use when:** Physical relief detail matters and textures, UVs, PBR, and rigs are unneeded.
- **Strict Boundaries (never promise):**
  - **No targeted semantic or color-zone splitting:** `tripo_segment_model` accepts only `source_model_id` and `segmentation_granularity` (`simple` / `balanced` / `detailed`)—never target part names ("only split the hat") or N-color masks. Explain this boundary upfront before running generic segmentation.
  - **No slicer guarantees:** Studio MCP never certifies watertight/manifold closure, wall thickness, hollowing, print supports, or G-code; always instruct verifying closure, scale, supports, and selectable parts in the slicer.

## Entry State & Resumption

| Verified input you already have | Resume at |
| --- | --- |
| Prompt, single upload (`image_key` / `image_id`), or distinct multi-view keys | Stage 1 (`tripo_*_to_model`, HD `v3.1-20260211`, `geometry_quality: "detailed"`, `texture: false`) |
| Existing HD `model_id` needing automatic segmentation | Stage 2 (`tripo_segment_model`) |
| Existing segmented `model_id` + user requests completing/filling/capping parts | Stage 3 (`tripo_complete_model`: omit `part_names` for all parts; require `parts_known: true` for selected parts) |
| Existing print-ready `model_id` needing `.stl` or `.3mf` | Stage 4 (`tripo_export_model` -> `tripo_get_model_export`, omitting `texture_packaging`) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Execution Notes |
| --- | --- | --- | --- |
| 1. HD Sculpture | `tripo_image_to_model` / `tripo_multiview_to_model` / `tripo_text_to_model` | `family: "hd"`, `model_version: "v3.1-20260211"`, `geometry_quality: "detailed"`, `texture: false` | Omit `pbr`, `texture_quality`, `delight`; pass `prompt_text` **only** to `tripo_text_to_model` (never to image/multiview tools); do not substitute `generate_parts: true` when post-stage `tripo_segment_model` was requested |
| 2. Auto-Segment *(opt.)* | `tripo_segment_model` | `segmentation_granularity: "balanced"` / `"simple"` / `"detailed"` | Skip for single solid prints; confirm first if user asked for specific named parts or color zones |
| 3. AI Completion *(opt.)* | `tripo_complete_model` | **All parts:** omit `part_names` (do NOT force `tripo_get_model_asset` or block on `parts_known: false`). **Selected parts** (e.g., "cap/complete ONLY `'torso'` and `'shield'`"): check `tripo_get_model_asset` (`parts_known: true`) and call `tripo_complete_model` with those exact `part_names` | Run only when completing/filling/capping missing part geometry is requested (state it performs AI geometry completion, not guaranteed watertight quick-cap closure) |
| 4. Export Print File | `tripo_export_model` -> `tripo_get_model_export` | `format: "3mf"` (multi-part / Bambu Studio) or `"stl"` (single solid); omit `texture_packaging` | Poll export task -> fetch signed `.3mf` / `.stl` `download_url` |

## Verification Gates

- **Machine Gate:** Omit `pbr`/`texture_quality`/`delight` on `texture: false`; NEVER pass `prompt_text` to `tripo_image_to_model` or `tripo_multiview_to_model`; never run UV, texture, PBR, upscale, rig, or retarget tools on geometry-only print flows; omit `part_names` on full-model `tripo_complete_model`; always finish with `tripo_get_model_export`.
- **Approval Gate:** Deliver a single solid print unless splitting/completion was requested; confirm before running `tripo_segment_model` when the user requested targeted part/color boundaries.
- **Blocking Gate:** For **selected-part** `tripo_complete_model`, if `tripo_get_model_asset` returns `parts_known: false` (catalogue unavailable) or lacks a requested part name, **STOP** that selected-part step—never guess part names and never silently expand to all parts.

## Pitfalls & Anti-Patterns

- **Promising exact color zones, guaranteed quick-cap closure, or slicer-ready watertightness:** Automatic segmentation takes granularity only, and `tripo_complete_model` is AI geometry completion rather than certified manifold capping.
- **Blocking full-model `tripo_complete_model` on `parts_known: false` or skipping selected-part `tripo_complete_model` when `parts_known: true`:** Omit `part_names` for all parts; pass verified `part_names` when `parts_known: true` for selected parts.

## Deliverable & Downstream Handoff

- **Deliver:** Final `model_id`, `export_id`, format (`3mf` / `stl`), signed `download_url`, and verified `part_names` when available.
- **Slicer Handoff:** Open in Bambu Studio / PrusaSlicer / Chitubox, verify manifold closure, scale, wall thickness, and print supports, and confirm separately selectable parts before mapping filament slots.

## Example Prompt & Expected Outcome

> **User:** *"Turn my uploaded corgi photo (`image_key`) into a multi-part `.3mf` figurine for Bambu Studio: run balanced automatic part segmentation, run AI part completion across all parts, and export `.3mf` without textures or rigging."*
> **Expected flow:** `tripo_image_to_model` (`hd`, `v3.1-20260211`, `geometry_quality: "detailed"`, `texture: false`, NO `prompt_text`) -> `tripo_segment_model` (`balanced`) -> `tripo_complete_model` (`part_names` omitted) -> `tripo_export_model` (`format: "3mf"`) -> `tripo_get_model_export` + slicer verification note.

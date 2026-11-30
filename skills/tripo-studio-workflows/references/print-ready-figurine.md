# Playbook: Multi-Color 3D Print Figurine & Miniature

```text
Single-Piece Print: [Ref / Prompt] -> (1) HD Detailed (Untextured) -> (4) Export STL / 3MF -> [Slicer]
Multi-Color Print:  [Ref / Prompt] -> (1) HD Detailed (Untextured) -> (2) Segment -> (3) Asset Check + Complete (Cap Cuts) -> (4) Export 3MF -> [Bambu Studio]
```

## Quick Overview

- **Best for:** Tabletop miniatures, collectible figurines, pet busts, and multi-color Bambu AMS models exported as `.3mf` or `.stl` (geometry-only—no wasted UV/PBR/rig credits).
- **Skip if:** You need textured real-time game models ([Game Character Low-Poly](game-character-lowpoly.md)) or film renders ([Film & Hero High-Detail](film-hero-highdetail.md)).
- **Typical stages:** 2 stages for single solid print (`HD untextured -> Export STL/3MF`); 4 stages for multi-color AMS print (`HD untextured -> Segment -> Complete -> Export 3MF`).

## Goal & Exclusions

Produce a crisp, high-detail geometric sculpture—optionally split into capped multi-color parts—exported as `3mf`, `stl`, or `obj` for FDM/SLA 3D printing (Bambu Studio, PrusaSlicer, Chitubox).

- **Use when:** Physical sculpture detail and optional capped color parts matter; textures, UVs, PBR, and skeletal rigs are unnecessary.
- **Strict Exclusions (never promise):** Studio MCP does **NOT** certify watertightness, adjust wall thickness, hollow resin prints, add print supports, orient on a build plate, or generate G-code. Always direct the user to verify those in their slicer.

## Entry State & Resumption

| What you already have | Start at |
| --- | --- |
| Text prompt or uploaded image (`image_key` / `image_id`) / multi-view keys | Stage 1 (`tripo_*_to_model`, HD `v3.1-20260211`, `texture: false`) |
| Existing HD `model_id` needing multi-color part splitting | Stage 2 (`tripo_segment_model`) |
| Existing segmented `model_id` needing cut-face capping | Stage 3 (`tripo_get_model_asset` -> `tripo_complete_model`) |
| Existing print-ready `model_id` needing `.stl` or `.3mf` | Stage 4 (`tripo_export_model` -> `tripo_get_model_export`) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Purpose |
| --- | --- | --- | --- |
| 1. HD Sculpture | `tripo_image_to_model` / `tripo_multiview_to_model` / `tripo_text_to_model` | `family: "hd"`, `model_version: "v3.1-20260211"`, `geometry_quality: "detailed"`, `texture: false` | High-relief untextured sculpture (omit `pbr`/`texture_quality`/`delight`; never pass `prompt_text` to image/multiview tools) |
| 2. Split *(AMS only)* | `tripo_segment_model` | `segmentation_granularity: "balanced"` / `"simple"` / `"detailed"` | Separate semantic parts (hair, outfit, base) ONLY when multi-color splitting is requested |
| 3. Cap Cuts *(AMS only)* | `tripo_get_model_asset` -> `tripo_complete_model` | Verify `parts_known: true` + `part_names` first | Seal open cut cross-sections so split parts print solidly |
| 4. Export Print File | `tripo_export_model` -> `tripo_get_model_export` | `format: "3mf"` (multi-color / Bambu Studio) or `"stl"` (universal single mesh) | Retrieve signed `.3mf` / `.stl` `download_url` |

1. **Generate high-detail untextured HD sculpture:**
   - Call `tripo_image_to_model`, `tripo_multiview_to_model`, or `tripo_text_to_model` with `family: "hd"`, `model_version: "v3.1-20260211"`, `geometry_quality: "detailed"`, and `texture: false` (completely omit `pbr`, `texture_quality`, `delight`).
   - **Important:** Only `tripo_text_to_model` accepts `prompt_text`. When using `tripo_image_to_model` or `tripo_multiview_to_model`, **never** pass `prompt_text`—rely strictly on the uploaded reference key(s). (If using `tripo_text_to_model` and the user asked for a display base, include the base in `prompt_text`.)
   - Do not substitute `generate_parts: true` when post-generation semantic splitting (`tripo_segment_model`) was requested. Poll -> `hd_model_id`.
2. **Semantic part split (ONLY if multi-color / separable parts were requested):**
   - If the user asked for a single solid print (or did not request parts), skip Stages 2–3 and jump directly to Stage 4.
   - Otherwise call `tripo_segment_model` (`source_model_id = hd_model_id`, `segmentation_granularity: "balanced"` or requested) -> poll `seg_model_id`.
3. **Cap exposed cut cross-sections (`tripo_complete_model`):**
   - Call `tripo_get_model_asset` on `seg_model_id` to verify `parts_known: true` and read authoritative `part_names`.
   - Call `tripo_complete_model` (`source_model_id = seg_model_id`, passing verified `part_names` or omitting only when completing the entire verified catalogue). Poll -> `capped_model_id`.
4. **Export printable file (`3mf` or `stl`):**
   - Call `tripo_export_model` (`source_model_id = capped_model_id` or `hd_model_id`, `format: "3mf"` or `"stl"`).
   - Poll `tripo_get_model_task` -> `export_id` -> call `tripo_get_model_export` for signed `download_url`.

## Verification Gates

- **Machine Gate:**
  - `texture: false` MUST omit `pbr`, `texture_quality`, and `delight`; NEVER pass `prompt_text` to `tripo_multiview_to_model` or `tripo_image_to_model`.
  - Never run `tripo_uv_unwrap`, `tripo_texture_model`, `tripo_generate_pbr`, `tripo_texture_upscale`, `tripo_rig_model`, or `tripo_retarget_model` on a geometry-only 3D print workflow.
  - Never call `tripo_complete_model` until `tripo_get_model_asset` confirms `parts_known: true`.
  - Always finish with `tripo_get_model_export` to return the actual signed `.3mf`/`.stl` `download_url`.
- **Approval Gate:**
  - If the user asks for "a 3D printable figurine" without mentioning multi-color or splitting, deliver the single solid model (or ask once before running `tripo_segment_model` + `tripo_complete_model`).
- **Blocking Gate:**
  - If `tripo_get_model_asset` returns `parts_known: false`, **STOP** before calling `tripo_complete_model`; never invent part names.

## Pitfalls & Anti-Patterns

- **Passing `prompt_text` to `tripo_multiview_to_model` or `tripo_image_to_model`:** Rejected as a schema error; only `tripo_text_to_model` accepts `prompt_text`.
- **Wasting credits on UV/PBR/textures or rigging for a physical print:** Slicers ignore PBR maps and skeletal rigs.
- **Exporting straight after `tripo_segment_model` without `tripo_complete_model`:** Leaves open hollow cut faces that cause non-manifold errors in slicers.
- **Promising "guaranteed watertight / print-ready without slicer checks":** Always remind the user to verify manifold repair, scale, wall thickness, and print supports in their slicer.

## Deliverable & Downstream Handoff

- **Deliver:** Final `model_id`, `export_id`, format (`3mf` / `stl`), signed `download_url`, and verified `part_names` (if split & capped).
- **Slicer Handoff:** Open `.3mf` in Bambu Studio (or `.stl` in PrusaSlicer / Chitubox), assign filament slots per part, check scale / manifold repair / wall thickness, and add print supports before slicing.

## Example Prompt & Expected Outcome

> **User:** *"Turn my uploaded corgi photo (`image_key`) into a multi-color Bambu Studio 3D-printable figurine: split into balanced parts, cap cut faces so parts are solid, and export `.3mf` without textures or rigging."*
> **Expected flow:** `tripo_image_to_model` (`hd`, `v3.1-20260211`, `geometry_quality: "detailed"`, `texture: false`, NO `prompt_text`) -> `tripo_segment_model` (`balanced`) -> `tripo_get_model_asset` (`parts_known: true`) -> `tripo_complete_model` -> `tripo_export_model` (`format: "3mf"`) -> `tripo_get_model_export` + slicer checklist note.

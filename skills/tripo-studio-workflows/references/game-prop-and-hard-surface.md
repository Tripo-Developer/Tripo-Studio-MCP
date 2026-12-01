# Playbook: Game Prop, Weapon, Vehicle & Hard-Surface Asset

```text
Route A (Fast Prop):  [Input] -> Smart Mesh (Untextured) -> UV -> Texture + PBR -> [Game Prop]
Route B (Baked Prop): [Input] -> HD (Untextured) -> Segment -> Asset Check (parts_known) -> Smart Low Poly (do_bake) -> UV -> Texture + PBR -> [Baked Prop]
```

## Quick Overview

- **Best for:** Real-time game props, weapons, crates, vehicles, and high-to-low normal-baked assets for Unity, Unreal, Roblox, Godot, or WebGL.
- **Skip if:** You need a rigged character ([Game Character Low-Poly](game-character-lowpoly.md)), film closeup sculpt ([Film & Hero High-Detail](film-hero-highdetail.md)), or 3D print ([Print-Ready Figurine](print-ready-figurine.md)).
- **Typical stages:** Route A = 4 stages (direct Smart Mesh); Route B = 6–7 stages (HD -> Segment -> Verified `part_names` -> `tripo_smart_low_poly_model` bake -> UV -> Texture + PBR).

## Goal & Exclusions

Deliver rigid or multi-part game props with controlled poly counts, clean UVs, and delighted PBR maps—without unnecessary rigging.
- **Use when:** Building static props, weapons/vehicles, or intricate low-poly props requiring `do_bake: true` normal baking.
- **Do NOT use when:** Rigging characters or exporting geometry-only physical prints.

## Entry State & Resumption

| Verified input you already have | Route & resume point |
| --- | --- |
| Prompt or image (`image_key` / `image_id`): single-piece <=50k tris (<=25k quads), no bake | **Route A Stage 1:** `tripo_*_to_model` (`smart_mesh`, `Nexus-v2.0-20260801`, `texture: false`) |
| Prompt or image: ornate detachable-part prop needing `500–20k` normal bake | **Route B Stage 1:** `tripo_*_to_model` (`hd`, `v3.1-20260211`, `texture: false`, opt. `generate_parts: true` + `segmentation_granularity`) |
| Existing HD untextured unsegmented `model_id` / segmented `model_id` (Route B) | `tripo_segment_model` -> `tripo_get_model_asset` (`parts_known: true`) -> `tripo_smart_low_poly_model` |
| Existing low-poly untextured `model_id` | `tripo_uv_unwrap` -> `tripo_texture_model` -> `tripo_generate_pbr` |

## Canonical MCP Pipeline

| Stage | Route A (Direct Smart Mesh) | Route B (HD -> Smart Low Poly Bake) |
| --- | --- | --- |
| 1. Base Mesh | `tripo_*_to_model` (`smart_mesh`, `Nexus-v2.0-20260801`, `quad: false` `5k–10k` tris or `quad: true` <=`25k`, `texture: false`; omit `pbr`/`texture_quality`/`delight`) | `tripo_*_to_model` (`hd`, `v3.1-20260211`, `texture: false`; omit `pbr`/`texture_quality`/`delight`; opt. `generate_parts: true` with explicit `segmentation_granularity`) |
| 2. Parts & Reduction | *(Skip—already low-poly)* | `tripo_segment_model` (if unsegmented) -> `tripo_get_model_asset` (`parts_known: true`) -> opt. `tripo_complete_model` (if completion requested) -> `tripo_smart_low_poly_model` (verified `part_names`, `face_limit`: `500–20,000` tri / `500–10,000` quad, `do_bake: true`) |
| 3. UV -> Texture -> PBR | `tripo_uv_unwrap` -> `tripo_texture_model` (`delight: true`, **EXACTLY ONE** reference) -> `tripo_generate_pbr` -> `tripo_get_model_asset` | Same (`tripo_uv_unwrap` -> `tripo_texture_model` -> `tripo_generate_pbr` -> `tripo_get_model_asset`) |
| 4. Export *(if requested)* | `tripo_export_model` -> `tripo_get_model_export` only for non-GLB (`fbx` with `texture_packaging`, plus `fbx_preset` if targeting `"blender"`/`"mixamo"`/`"3dsmax"`; `obj` with `texture_packaging: "zip"`; `usdz` omitting `texture_packaging`), `export_orientation`, or valid `texture_size` (`{512, 1024, 2048, 4096, 8192}`) | Same export contract (stop before export if `texture_size < 512` such as `256` is requested) |

## Verification Gates

- **Machine Gate:** Verify `parts_known: true` + exact `part_names` via `tripo_get_model_asset` before `tripo_smart_low_poly_model` (`<= 10,000` quad / `<= 20,000` tri); pass **EXACTLY ONE** reference to `tripo_texture_model`; never pass `prompt_text` to image/multiview modeling; never call `tripo_rig_model` on static props; enforce `tripo_export_model` `texture_size >= 512` and format-specific `texture_packaging`.
- **Approval Gate:** Confirm before switching between Route A and Route B when face limits or part goals conflict.
- **Blocking Gate:** Stop upfront if requested `texture_size < 512` (e.g., `256`, offer `512` minimum) or face limits are out of range. `parts_known: false` means the server part catalogue is unavailable (not unsegmented): **STOP** before `tripo_smart_low_poly_model` or selected-part `tripo_complete_model` without guessing names or expanding to all parts (full-model `tripo_complete_model` omits `part_names` and is unblocked).

## Pitfalls & Anti-Patterns

- **Calling `tripo_remesh_model` on a segmented or textured prop:** Rejected by server; use `tripo_smart_low_poly_model` for segmented props.
- **Combining `image_key` + `prompt_text` or omitting `delight: true`:** Breaks schema or bakes harsh shadows into game albedo maps.

## Deliverable & Downstream Handoff

- **Deliver:** Final `model_id`, route (`A` vs `B`), face/topology config, `model_url` (or export `download_url`), and verified `part_names` if segmented.
- **Engine Notes:** Bottom-center pivot by default; decode Meshopt GLB with `gltf-transform copy` / `dequantize` if an older DCC importer fails.

## Example Prompt & Expected Outcome

> **User:** *"Take my untextured HD treasure chest (`model_id`), segment it into parts, bake down to 8,000 triangles with `do_bake: true`, unwrap UVs, and apply a 2K delighted PBR texture (`'weathered oak chest with brass bands'`)."*
> **Expected flow:** `tripo_segment_model` -> `tripo_get_model_asset` (`parts_known: true`) -> `tripo_smart_low_poly_model` (`part_names`, `face_limit: 8000`, `quad: false`, `do_bake: true`) -> `tripo_uv_unwrap` -> `tripo_texture_model` (`prompt_text` only, `delight: true`) -> `tripo_generate_pbr` -> `tripo_get_model_asset`.

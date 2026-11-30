# Playbook: Game Prop, Weapon, Vehicle & Hard-Surface Asset

```text
Route A (Fast Prop):  [Input] -> Smart Mesh (Untextured) -> UV -> Texture + PBR -> [Game Prop]
Route B (Baked Prop): [Input] -> HD (Untextured) -> Segment -> Asset Check (parts_known) -> Smart Low Poly (do_bake) -> UV -> Texture + PBR -> [Baked Prop]
```

## Quick Overview

- **Best for:** Frame-rate-friendly game props, weapons, vehicles, crates, and detachable-part assets for Unity, Unreal, Roblox, Godot, or WebGL.
- **Skip if:** You need a rigged humanoid character ([Game Character Low-Poly](game-character-lowpoly.md)), film closeup sculpt ([Film & Hero High-Detail](film-hero-highdetail.md)), or 3D print ([Print-Ready Figurine](print-ready-figurine.md)).
- **Typical stages:** Route A = 4 stages (direct low-poly); Route B = 6–7 stages (HD -> Segment -> Verified `part_names` -> `tripo_smart_low_poly_model` bake -> UV -> Texture -> PBR).

## Goal & Exclusions

Deliver rigid or detachable-part game assets with controlled polygon counts, clean UVs, and real-time PBR materials—without wasting credits on unnecessary rigging.

- **Use when:** Building static props, hard-surface vehicles/weapons, or intricate low-poly props needing high-to-low normal baking.
- **Do NOT use when:** Rigging humanoid characters or preparing un-textured physical 3D prints.

## Choose the Route

| Route | Choose when | Core chain |
| --- | --- | --- |
| **Route A: Direct Smart Mesh** | Single-piece rigid prop, budget <= 50k tris (or <= 25k quads), no high-to-low normal bake required | `image/multiview/text_to_model` (`smart_mesh`, `Nexus-v2.0-20260801`, `texture: false`) -> `tripo_uv_unwrap` -> `tripo_texture_model` -> `tripo_generate_pbr` |
| **Route B: HD -> Smart Low Poly Bake** | Ornate prop / weapon / vehicle with detachable parts, strict `500–20,000` face cap, and high-to-low detail baking (`do_bake: true`) | `image/multiview/text_to_model` (`hd`, `v3.1-20260211`, `texture: false`, opt. `generate_parts: true`) -> `tripo_segment_model` (if unsegmented) -> `tripo_get_model_asset` (`parts_known: true`) -> `tripo_smart_low_poly_model` (`do_bake: true`) -> `tripo_uv_unwrap` -> `tripo_texture_model` -> `tripo_generate_pbr` |

## Entry State & Resumption

| What you already have | Start at |
| --- | --- |
| Single concept image (`image_key` / `image_id`) or prompt | Route A or Route B Stage 1 |
| Existing HD untextured unsegmented `model_id` (Route B) | `tripo_segment_model` -> `tripo_get_model_asset` -> `tripo_smart_low_poly_model` |
| Existing segmented `model_id` (Route B) | `tripo_get_model_asset` (verify `parts_known: true` + `part_names`) -> `tripo_smart_low_poly_model` |
| Existing low-poly untextured `model_id` | `tripo_uv_unwrap` -> `tripo_texture_model` -> `tripo_generate_pbr` |

## Canonical MCP Pipeline

### Route A — Direct Smart Mesh Prop
1. **Generate untextured Smart Mesh:** Call `tripo_image_to_model`, `tripo_multiview_to_model`, or `tripo_text_to_model` with `family: "smart_mesh"`, `model_version: "Nexus-v2.0-20260801"`, `texture: false` (omit `pbr`, `texture_quality`, `delight`). Use `quad: false` (e.g., `face_limit: 5000–10000` tris) for rigid props unless editable quads (`quad: true`, max `25,000`) are requested. Poll -> `mesh_id`.
2. **UV -> Texture -> PBR:** Run `tripo_uv_unwrap` (`mesh_id`) -> `tripo_texture_model` (`texture_quality: "standard"` or requested tier, `delight: true`, **exactly ONE** reference) -> `tripo_generate_pbr` -> `tripo_get_model_asset`.

### Route B — HD High-to-Low Baked Prop
1. **Generate untextured HD base:** Call `tripo_multiview_to_model`, `tripo_image_to_model`, or `tripo_text_to_model` with `family: "hd"`, `model_version: "v3.1-20260211"`, `texture: false` (omit `pbr`, `texture_quality`, `delight`).
   - If the user wants direct part generation during HD creation, set `generate_parts: true` with explicit `segmentation_granularity` (`"simple"`, `"balanced"`, or `"detailed"`). Poll -> `hd_id`.
2. **Segment & Verify `part_names`:**
   - If not already segmented, call `tripo_segment_model` (`source_model_id = hd_id`, `segmentation_granularity: "balanced"` or requested) -> `seg_id`.
   - Call `tripo_get_model_asset` on `seg_id` (or `hd_id` if `generate_parts: true`) and confirm `parts_known: true` and exact `part_names`.
   - *(Optional)* Run `tripo_complete_model` with verified `part_names` if detachable parts need sealed cut faces before reduction.
3. **Smart Low Poly + Normal Bake:**
   - Call `tripo_smart_low_poly_model`: `source_model_id`, exact `part_names` from `tripo_get_model_asset`, `face_limit` (`500–20,000` tris; `500–10,000` when `quad: true`), explicit `quad`, and `do_bake: true`. Poll -> `lowpoly_id`.
4. **UV -> Texture -> PBR -> Optional Export:**
   - Run `tripo_uv_unwrap` -> `tripo_texture_model` (`delight: true`, **exactly ONE** reference) -> `tripo_generate_pbr` -> `tripo_get_model_asset`.
   - Call `tripo_export_model` only if a non-GLB format (`fbx`, `obj`, `usdz`), `fbx_preset`, `texture_packaging`, or `export_orientation` was requested.

## Verification Gates

- **Machine Gate:**
  - `tripo_smart_low_poly_model` MUST receive authoritative `part_names` verified via `tripo_get_model_asset` (`parts_known: true`); never invent part names or skip the asset check.
  - Enforce `face_limit` <= `10,000` for `quad: true` and <= `20,000` for `quad: false` on `tripo_smart_low_poly_model`.
  - `tripo_texture_model` MUST receive **EXACTLY ONE** of `image_key`, `image_id`, `images`, or `prompt_text`; never pass `prompt_text` to `tripo_image_to_model` or `tripo_multiview_to_model`.
  - Never call `tripo_rig_model` on static props/weapons/architecture unless rigging an articulated creature was explicitly requested.
  - HD `generate_parts: true` requires `texture: false` and explicit `segmentation_granularity`.
- **Approval Gate:**
  - Confirm before switching between Route A and Route B if the user's face budget or detachable-part goal conflicts with their first choice.
- **Blocking Gate:**
  - If `tripo_get_model_asset` returns `parts_known: false`, **STOP** before calling `tripo_smart_low_poly_model` or `tripo_complete_model`; never guess part names from mesh nodes.

## Pitfalls & Anti-Patterns

- **Calling `tripo_remesh_model` on a segmented or textured prop:** `tripo_remesh_model` strictly rejects segmented or textured models; use `tripo_smart_low_poly_model` for segmented assets.
- **Passing BOTH `image_key` AND `prompt_text` to `tripo_texture_model`:** Always supply exactly one primary reference.
- **Omitting `delight: true` on game prop textures:** Leaves harsh baked lighting in albedo maps under real-time game lights.

## Deliverable & Downstream Handoff

- **Deliver:** Final `model_id`, route used (Route A Smart Mesh vs Route B HD-baked Smart Low Poly), face/topology config, `model_url` (or export `download_url`), and verified `part_names` when segmented.
- **Engine Notes:** Bottom-center pivot by default; decode Meshopt GLBs with `gltf-transform copy` / `dequantize` if an older DCC importer fails.

## Example Prompt & Expected Outcome

> **User:** *"Take my untextured HD treasure chest (`model_id`), segment it into parts, bake down to 8,000 triangles with `do_bake: true`, unwrap UVs, and apply a 2K delighted PBR texture (`'weathered oak chest with brass bands'`)."*
> **Expected flow:** `tripo_segment_model` -> `tripo_get_model_asset` (`parts_known: true`) -> `tripo_smart_low_poly_model` (`part_names`, `face_limit: 8000`, `quad: false`, `do_bake: true`) -> `tripo_uv_unwrap` -> `tripo_texture_model` (`prompt_text` only, `delight: true`) -> `tripo_generate_pbr` -> `tripo_get_model_asset` (no `tripo_remesh_model`, no `tripo_rig_model`).

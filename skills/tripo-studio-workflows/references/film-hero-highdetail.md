# Playbook: Film Closeup & High-Detail Hero Asset

```text
[Ref / Multi-View] -> (1) HD Detailed (Untextured) -> (2) Whole-Model Quad Remesh -> (3) UV Unwrap -> (4) 4K/8K Texture + PBR -> (5) DCC Export
```

## Quick Overview

- **Best for:** Film closeups, offline renders, and clean quad sculpting base meshes (`20k–50k` quads) with 4K/8K textures and Blender/Maya/ZBrush/C4D FBX or USDZ handoff.
- **Skip if:** You need mobile/Roblox low-poly game assets ([Game Character Low-Poly](game-character-lowpoly.md)) or geometry-only 3D prints ([Print-Ready Figurine](print-ready-figurine.md)).
- **Typical stages:** 5–6 sequential stages (HD untextured -> Quad Remesh -> UV Unwrap -> High-Res Texture + PBR -> optional Upscale -> DCC Export).

## Goal & Exclusions

Produce a high-detail hero asset with clean whole-model quad topology (`tripo_remesh_model`), fresh UVs, high-resolution delighted textures (`detailed` 4K or `extreme` 8K where entitled), PBR channels, and DCC-ready export.

- **Use when:** Visual fidelity, quad edge flow for manual artist refinement, and crisp closeup textures are top priorities.
- **Do NOT use when:** Targeting strict low-poly budgets or segmented multi-part baking (use [Game Prop & Hard-Surface](game-prop-and-hard-surface.md) Route B).

## Entry State & Resumption

| What you already have | Start at |
| --- | --- |
| Blurry / low-res reference upload (`resource_key` / `image_id`) | Stage 0 (`tripo_upscale_image` -> fetch asset -> re-upload before modeling; pause if host cannot PUT bytes) |
| Crisp uploaded image or multi-view keys (`front` + >= 1 view) | Stage 1 (`tripo_image_to_model` / `tripo_multiview_to_model` HD `detailed`, `texture: false`) |
| Existing untextured, unsegmented HD `model_id` | Stage 2 (`tripo_remesh_model` with `quad: true`) |
| Existing remeshed untextured `model_id` | Stage 3 (`tripo_uv_unwrap` -> `tripo_texture_model`) |
| Existing textured hero `model_id` needing sharper maps | Stage 5 (`tripo_texture_upscale`) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Purpose |
| --- | --- | --- | --- |
| 0. Image Prep *(opt.)* | `tripo_upscale_image` / `tripo_generate_multiview_images` | `model: "default"`, poll `tripo_get_image_task` + `tripo_get_image_asset` | Sharpen blurry refs or create multi-views (re-upload required before modeling) |
| 1. HD Base | `tripo_multiview_to_model` / `tripo_image_to_model` / `tripo_text_to_model` | `family: "hd"`, `model_version: "v3.1-20260211"`, `geometry_quality: "detailed"`, `texture: false` | High-detail untextured unsegmented whole mesh (omit `pbr`/`texture_quality`/`delight`/`generate_parts`) |
| 2. Quad Remesh | `tripo_remesh_model` | `quad: true`, `face_limit: 20000–50000` (range `500–50000`) | Clean whole-model quad topology for sculpting/subdivision |
| 3. UV Unwrap | `tripo_uv_unwrap` | `source_model_id = remesh_id` | Fresh UVs **after** remesh (remesh invalidates old UVs) |
| 4. Texture + PBR | `tripo_texture_model` -> `tripo_generate_pbr` | `texture_quality: "detailed"` (4K) / `"extreme"` (8K) / `"standard"` (2K), `delight: true`, **exactly ONE** reference | High-res delighted albedo + PBR maps |
| 5. Upscale *(opt.)* | `tripo_texture_upscale` | `texture_quality: "detailed"` or `"extreme"` | Upgrade existing textured hero maps for closeups |
| 6. DCC Export *(opt.)* | `tripo_export_model` -> `tripo_get_model_export` | `format: "fbx"`, `fbx_preset: "blender"`, `texture_packaging: "embedded"`, `texture_size: 4096` (or `format: "usdz"`) | Artist-ready DCC handoff |

1. **Image preprocessing handoff (if blurry or single-view):**
   - Run `tripo_upscale_image` -> poll `tripo_get_image_task` -> `tripo_get_image_asset`.
   - **Important:** `tripo_image_to_model` and `tripo_multiview_to_model` accept upload-backed inputs only. If the current session cannot download and PUT bytes via `tripo_create_image_upload_grant`, **pause here** and deliver the upscaled image `download_url` + re-upload instructions instead of calling modeling with the generated `image_id`.
2. **Generate untextured HD base -> Quad Remesh:**
   - Keep Stage 1 **untextured (`texture: false`) and unsegmented** so `tripo_remesh_model` succeeds.
   - Run `tripo_remesh_model` (`quad: true`, `face_limit` `500–50,000`) -> poll `remesh_id`.
3. **UV Unwrap -> Texture -> PBR -> Optional Upscale & Export:**
   - Run `tripo_uv_unwrap` on `remesh_id` **before** `tripo_texture_model`.
   - Supply **EXACTLY ONE** reference (`image_key`, `image_id`, `images`, or `prompt_text`) to `tripo_texture_model`.
   - Chain `tripo_generate_pbr`, optional `tripo_texture_upscale`, and `tripo_export_model` + `tripo_get_model_export` when FBX/USDZ was requested.

## Verification Gates

- **Machine Gate:**
  - `tripo_remesh_model` MUST receive an **untextured, unsegmented** whole model with `face_limit` in `500–50,000`.
  - `tripo_uv_unwrap` MUST run **after** `tripo_remesh_model` and **before** `tripo_texture_model`.
  - `tripo_texture_model` MUST receive **EXACTLY ONE** reference input (never combine `image_key` with `prompt_text`); never pass `prompt_text` to `tripo_image_to_model` or `tripo_multiview_to_model`.
  - Never pass a generated `image_id` from `tripo_upscale_image` directly into `tripo_image_to_model` without re-uploading via `tripo_create_image_upload_grant`.
- **Approval Gate:**
  - 4K (`detailed`), 8K (`extreme`), and `tripo_texture_upscale` carry higher tier/credit requirements (8K is Max-tier restricted); confirm tier if the user did not specify one.
- **Blocking Gate:**
  - On `entitlement_rejected`, report the exact enum sent (`detailed` or `extreme`) and stop cleanly without guessing another tier or promising Studio-side trials.
  - On generated-image handoff without local HTTP/upload capability, pause after `tripo_get_image_asset` and ask for the re-uploaded `object_key`.

## Pitfalls & Anti-Patterns

- **Generating with `texture: true` before `tripo_remesh_model`:** Creation rejects textured or segmented models on `tripo_remesh_model`.
- **Running `tripo_uv_unwrap` before `tripo_remesh_model`:** Remeshing rebuilds topology and discards earlier UVs.
- **Passing BOTH `image_key` AND `prompt_text` to `tripo_texture_model`:** Rejected as invalid arguments.

## Deliverable & Downstream Handoff

- **Deliver:** Final `model_id`, topology & texture resolution summary, `model_url`, and `export_id` + signed `download_url` when DCC export ran.
- **Artist Notes:** Quad remesh output imports cleanly into Blender, Maya, ZBrush, or C4D for subdivision/sculpting; decode Meshopt GLB via `gltf-transform copy` / `dequantize` if an importer rejects compressed GLB.

## Example Prompt & Expected Outcome

> **User:** *"Create a film close-up knight bust from `image_key`: detailed HD mesh, remesh to 30,000 quads for Blender, unwrap UVs, 4K delighted texture from the image + PBR, export Blender FBX with embedded 4096 textures."*
> **Expected flow:** `tripo_image_to_model` (`hd`, `v3.1-20260211`, `geometry_quality: "detailed"`, `texture: false`) -> `tripo_remesh_model` (`quad: true`, `face_limit: 30000`) -> `tripo_uv_unwrap` -> `tripo_texture_model` (`image_key` ONLY, `texture_quality: "detailed"`, `delight: true`) -> `tripo_generate_pbr` -> `tripo_export_model` (`fbx`, `blender`, `embedded`, `4096`) -> `tripo_get_model_export`.

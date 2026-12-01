# Playbook: Film Closeup & High-Detail Hero Asset

```text
[Ref / Multi-View] -> (1) HD Detailed (Untextured) -> (2) Whole-Model Quad Remesh -> (3) UV Unwrap -> (4) 4K/8K Texture + PBR -> (5) DCC Export
```

## Quick Overview

- **Best for:** Film closeups, offline renders, and clean quad sculpting bases (`20k–50k` quads) with 4K/8K textures and Blender/Maya/ZBrush/C4D FBX or USDZ handoff.
- **Skip if:** You need mobile/Roblox low-poly characters ([Game Character Low-Poly](game-character-lowpoly.md)) or geometry-only 3D prints ([Print-Ready Figurine](print-ready-figurine.md)).
- **Typical stages:** 5–6 sequential stages (HD untextured -> Quad Remesh -> UV Unwrap -> High-Res Texture + PBR -> optional Upscale -> DCC Export).

## Goal & Exclusions

Produce a closeup hero model with whole-model quad topology (`tripo_remesh_model`), fresh UVs, delighted 4K/8K textures + PBR maps, and DCC export.
- **Use when:** Quad edge flow for artist sculpting/subdivision and crisp closeup maps are top priorities.
- **Do NOT use when:** Targeting ultra-low-poly budgets or segmented multi-part baking ([Game Prop & Hard-Surface](game-prop-and-hard-surface.md) Route B).

## Entry State & Resumption

| Verified input you already have | Resume at |
| --- | --- |
| Blurry / low-res upload (`resource_key` / `image_id`) | Stage 0 (`tripo_upscale_image` -> `tripo_get_image_asset` -> re-upload via grant; pause with `download_url` if host cannot PUT bytes) |
| Crisp uploaded image or distinct multi-view keys (`front` + >= 1 view) | Stage 1 (`tripo_image_to_model` / `tripo_multiview_to_model`, HD `detailed`, `texture: false`) |
| Existing untextured, unsegmented HD `model_id` / remeshed `model_id` | Stage 2 (`tripo_remesh_model` `quad: true`) / Stage 3 (`tripo_uv_unwrap` -> `tripo_texture_model`) |
| Existing textured hero `model_id` needing sharper maps | Stage 5 (`tripo_texture_upscale`) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Execution Notes |
| --- | --- | --- | --- |
| 0. Image Prep *(opt.)* | `tripo_upscale_image` / `tripo_generate_multiview_images` | `model: "default"`; poll `tripo_get_image_task` + `tripo_get_image_asset` | Generated images cannot feed modeling directly—re-upload via `tripo_create_image_upload_grant` or pause with `download_url` |
| 1. HD Base | `tripo_multiview_to_model` / `tripo_image_to_model` / `tripo_text_to_model` | `family: "hd"`, `model_version: "v3.1-20260211"`, `geometry_quality: "detailed"`, `texture: false` | Keep untextured & unsegmented (omit `pbr`, `texture_quality`, `delight`, `generate_parts`) |
| 2. Quad Remesh | `tripo_remesh_model` | `quad: true`, `face_limit: 20000–50000` (range `500–50000`) | Requires untextured, unsegmented, unrigged whole mesh |
| 3. UV Unwrap | `tripo_uv_unwrap` | `source_model_id = remesh_id` | Always run **after** `tripo_remesh_model` and **before** `tripo_texture_model` |
| 4. Texture + PBR (+ Upscale) | `tripo_texture_model` -> `tripo_generate_pbr` (+ opt. `tripo_texture_upscale`) | `texture_quality: "detailed"` (4K) / `"extreme"` (8K) / `"standard"` (2K), `delight: true`, **EXACTLY ONE** reference | Set `texture_alignment: "original_image"` when strict reference-art projection is requested |
| 5. DCC Export *(opt.)* | `tripo_export_model` -> `tripo_get_model_export` | `format: "fbx"`, explicit `fbx_preset: "blender"`, `texture_packaging: "embedded"`, `texture_size: 4096` (or `format: "usdz"` omitting `texture_packaging`) | Artist-ready DCC package |

## Verification Gates

- **Machine Gate:** `tripo_remesh_model` requires an untextured, unsegmented, unrigged whole model (`500–50,000`); run `tripo_uv_unwrap` after remesh and before texturing; pass **EXACTLY ONE** reference to `tripo_texture_model`; never pass generated `image_id`s from `tripo_upscale_image` into modeling without upload-grant re-upload.
- **Approval Gate:** Confirm before 4K (`detailed`), Max-tier 8K (`extreme`), or `tripo_texture_upscale` when tier was left unspecified.
- **Blocking Gate:** On `entitlement_rejected`, report the exact rejected enum (`detailed` or `extreme`) and stop cleanly without promising Studio trials or silently switching tiers. Pause after `tripo_get_image_asset` if the host cannot re-upload generated images.

## Pitfalls & Anti-Patterns

- **Setting `texture: true` or unwrapping UVs before `tripo_remesh_model`:** Remesh rejects textured/segmented meshes and overwrites prior UVs.
- **Calling `tripo_copy_model` just to keep the upstream HD mesh:** Post-processing is non-destructive; simply read `tripo_get_model_asset` on both the initial `hd_id` and final `model_id`.

## Deliverable & Downstream Handoff

- **Deliver:** Final `model_id` (plus preserved upstream `hd_id` + `model_url` via `tripo_get_model_asset` whenever keeping the HD source was requested, without calling `tripo_copy_model`), topology/texture resolution summary, `model_url`, and `export_id` + `download_url` when exported.
- **Artist Notes:** Imports cleanly into Blender, Maya, ZBrush, or C4D; decode Meshopt GLB via `gltf-transform copy` / `dequantize` if needed.

## Example Prompt & Expected Outcome

> **User:** *"Create a film close-up knight bust from `image_key`: detailed HD mesh, remesh to 30,000 quads for Blender, unwrap UVs, 4K delighted texture from the image + PBR, export Blender FBX with embedded 4096 textures."*
> **Expected flow:** `tripo_image_to_model` (`hd`, `v3.1-20260211`, `geometry_quality: "detailed"`, `texture: false`) -> `tripo_remesh_model` (`quad: true`, `face_limit: 30000`) -> `tripo_uv_unwrap` -> `tripo_texture_model` (`image_key` ONLY, `texture_quality: "detailed"`, `delight: true`) -> `tripo_generate_pbr` -> `tripo_export_model` (`fbx`, `blender`, `embedded`, `4096`) -> `tripo_get_model_export`.

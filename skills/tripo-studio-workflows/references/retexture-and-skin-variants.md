# Playbook: Retexture, Skin Variants & Local Mesh Import

```text
[Local Mesh or Existing model_id] -> (1) Upload+Import / Copy (opt.) -> (2) UV Unwrap (if needed) -> (3) Texture (1..N Skins) + PBR -> [Distinct Variant Links]
```

## Quick Overview

- **Best for:** Reskinning an existing `model_id`, creating multiple skin variants (`wooden` -> `golden` -> `cursed`), projecting an approved concept image faithfully, or importing a local GLB/FBX/OBJ/STL mesh to texture.
- **Skip if:** New 3D geometry must be generated from scratch ([Game Prop & Hard-Surface](game-prop-and-hard-surface.md) or [Game Character Low-Poly](game-character-lowpoly.md)).
- **Typical stages:** 2–4 stages depending on whether upload/import, copy, or UV unwrap is needed.

## Goal & Exclusions

Reuse verified geometry—an owned `model_id` or an uploaded local mesh—to generate clean retextured variants, PBR maps, or upscaled textures while keeping source and variant IDs distinct.
- **Use when:** Geometry is final and new textures, multiple skin variants, PBR maps, or upscaling are needed.
- **Do NOT use when:** Geometry itself must be created from scratch.

## Entry State & Resumption

| Verified input you already have | Resume at |
| --- | --- |
| Local `.glb`/`.fbx`/`.obj`/`.stl` metadata (`size_bytes`, no `resource_key`) | Stage 1a (`tripo_create_model_upload_grant` -> PUT `application/octet-stream` -> pause until uploaded) |
| Pre-uploaded `resource_key` | Stage 1b (`tripo_import_model` directly—never call upload grant again) |
| Existing `model_id` + explicit "make a copy first" | Stage 2 (`tripo_copy_model` -> texture copy) |
| Mesh without UVs (`use_original_uv: false`) / UV-ready `model_id` (`use_original_uv: true`) | Stage 3 (`tripo_uv_unwrap`) / Stage 4 (`tripo_texture_model` -> opt. `tripo_generate_pbr` / `tripo_texture_upscale`) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Execution Notes |
| --- | --- | --- | --- |
| 1. Import *(opt.)* | `tripo_create_model_upload_grant` -> `tripo_import_model` | PUT `Content-Type: application/octet-stream` + `required_headers`; pass `use_original_uv` when requested | Poll `tripo_get_model_task` to `success` -> `imported_model_id` |
| 2. Copy / UV *(if needed)* | `tripo_copy_model` / `tripo_uv_unwrap` | Stable `idempotency_key`; skip `tripo_uv_unwrap` when `use_original_uv: true` or already UV-ready | Call `tripo_copy_model` only when an isolated copy was explicitly requested |
| 3. Texture + PBR (1..N skins) | `tripo_texture_model` -> `tripo_generate_pbr` (+ opt. `tripo_texture_upscale`) | Explicit `texture_quality`, `delight: true`, **EXACTLY ONE** reference (`prompt_text` XOR `image_key` XOR `image_id` XOR `images`); set `texture_alignment: "original_image"` for strict reference-art fidelity | Serialize multiple variants on 1-slot plans; run `tripo_generate_pbr` on **every** variant when PBR is requested (and finish `tripo_generate_pbr` **before** `tripo_rig_model` if rigging follows) |
| 4. Deliver / Export | `tripo_get_model_asset` (+ opt. `tripo_export_model` -> `tripo_get_model_export`) | `fbx`: `texture_packaging` (`"embedded"`/`"zip"`, plus `fbx_preset` if targeting `"blender"`/`"mixamo"`/`"3dsmax"`); textured `obj`: `texture_packaging: "zip"`; `glb`/`stl`/`usdz`/`3mf`: omit `texture_packaging`; `texture_size` in `{512..8192}` | Map each variant name -> `model_id` -> `model_url` / `download_url` |

## Verification Gates

- **Machine Gate:** Model upload PUT MUST use `Content-Type: application/octet-stream`; `tripo_texture_model` requires explicit `texture_quality`, explicit `delight`, and **EXACTLY ONE** reference; verify `parts_known: true` via `tripo_get_model_asset` before part-scoped `part_names` texturing; on `tripo_export_model`, pass `texture_packaging` only on `fbx`/`obj` (`"zip"` for textured OBJ; `"embedded"` on OBJ requires `export_vertex_colors: true`) and omit it on `glb`/`stl`/`usdz`/`3mf`.
- **Approval Gate:** Confirm before launching `>= 3` paid variants or unspecified 4K/8K upscaling.
- **Blocking Gate:** If `tripo_import_model` fails (`status == "failed"`), **STOP** immediately without attempting UV, texturing, or export.

## Pitfalls & Anti-Patterns

- **Combining `image_key` + `prompt_text` or passing `texture_packaging` on `glb`/`usdz`/`3mf`:** Fails schema validation.
- **Running `tripo_generate_pbr` on only 1 of N variants or re-requesting an upload grant when `resource_key` is already given:** Run PBR per variant; import pre-uploaded keys directly.

## Deliverable & Downstream Handoff

- **Deliver:** Per-variant table (`variant_name`, `model_id`, `model_url`, plus `export_id` / `download_url` if exported).
- **Engine Notes:** Use distinct `name` values and `texture_packaging` (plus `fbx_preset: "blender"` / `"mixamo"` / `"3dsmax"` when targeting those DCCs; omit `fbx_preset` for plain Unity/Unreal FBX) when exporting FBX variants.

## Example Prompt & Expected Outcome

> **User:** *"Import my uploaded sword (`resource_key`, no UVs), unwrap UVs, and create two 2K delighted PBR skins: `'golden royal sword'` and `'dark cursed obsidian sword'`."*
> **Expected flow:** `tripo_import_model` -> `tripo_uv_unwrap` -> Variant 1 (`tripo_texture_model` + `tripo_generate_pbr` + `tripo_get_model_asset`) -> Variant 2 (`tripo_texture_model` + `tripo_generate_pbr` + `tripo_get_model_asset`), returning both distinct variant links.

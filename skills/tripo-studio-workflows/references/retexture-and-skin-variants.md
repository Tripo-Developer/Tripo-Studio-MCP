# Playbook: Retexture, Skin Variants & Local Mesh Import

```text
[Local Mesh or Existing model_id] -> (1) Upload+Import / Copy (opt.) -> (2) UV Unwrap (if needed) -> (3) Texture (1..N Skins) + PBR -> [Distinct Variant Links]
```

## Quick Overview

- **Best for:** Reskinning an existing `model_id`, generating multiple color/material variants (wooden -> golden -> cursed), upgrading textures/PBR, or importing a local GLB/FBX/OBJ/STL mesh to texture.
- **Skip if:** You need new geometry generated from scratch ([Game Prop & Hard-Surface](game-prop-and-hard-surface.md) or [Game Character Low-Poly](game-character-lowpoly.md)).
- **Typical stages:** 2–4 stages depending on whether upload/import, copy, or UV unwrap is needed.

## Goal & Exclusions

Reuse verified geometry—either an owned `model_id` or an uploaded local mesh—to produce clean retextured skins, PBR maps, or upscaled textures while keeping original and variant deliverables clearly separated.

- **Use when:** Geometry is already final and the user wants new textures, multiple skin variants, PBR maps, or texture upscaling.
- **Do NOT use when:** Geometry itself must be created or heavily redesigned.

## Entry State & Resumption

| What you already have | Start at |
| --- | --- |
| Local `.glb`, `.fbx`, `.obj`, or `.stl` file on host | Stage 1a (`tripo_create_model_upload_grant` -> PUT -> `tripo_import_model`) |
| Pre-uploaded remote `resource_key` | Stage 1b (`tripo_import_model` directly; do NOT call upload grant again) |
| Existing `model_id` + user wants original kept separate ("make a copy first") | Stage 2 (`tripo_copy_model` -> texture the copy) |
| Existing model without UVs (or imported with `use_original_uv: false`) | Stage 3 (`tripo_uv_unwrap`) |
| Existing UV-ready `model_id` (or `use_original_uv: true`) | Stage 4 (`tripo_texture_model` -> optional `tripo_generate_pbr` / `tripo_texture_upscale`) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Purpose |
| --- | --- | --- | --- |
| 1. Import *(opt.)* | `tripo_create_model_upload_grant` -> `tripo_import_model` | Upload PUT uses `Content-Type: application/octet-stream`; pass `use_original_uv` only if requested | Bring external GLB/FBX/OBJ/STL into Studio MCP |
| 2. Copy *(opt.)* | `tripo_copy_model` | `source_model_id`, stable `idempotency_key` | Create isolated editable copy when requested |
| 3. UV Unwrap *(if needed)* | `tripo_uv_unwrap` | Skip if `use_original_uv: true` or already UV-ready | Ensure clean UV layout before painting |
| 4. Texture + PBR (per skin) | `tripo_texture_model` -> `tripo_generate_pbr` (+ opt. `tripo_texture_upscale`) | Explicit `texture_quality`, `delight: true`, **EXACTLY ONE** primary reference (`prompt_text` / `image_key` / `image_id` / `images`) | Generate each skin variant + PBR maps |
| 5. Deliver / Export | `tripo_get_model_asset` (+ opt. `tripo_export_model`) | Export FBX (`texture_packaging: "embedded"` or `"zip"`) only if requested | Return clearly labeled per-variant IDs and links |

1. **Upload & Import Local Mesh (skip if `model_id` exists):**
   - If the user provides only local file metadata (format + `size_bytes`) with no `resource_key`, call `tripo_create_model_upload_grant` and instruct HTTP PUT with `Content-Type: application/octet-stream` and `required_headers` (stop before `tripo_import_model` until upload completes).
   - If the user already supplies an uploaded `resource_key`, call `tripo_import_model` directly -> poll `tripo_get_model_task` -> `imported_model_id`.
2. **Copy / UV Unwrap (only when needed):**
   - Call `tripo_copy_model` when the user asks to preserve an untouched copy first -> `copied_model_id`.
   - Run `tripo_uv_unwrap` if the mesh has no UVs; skip it when the user explicitly keeps original UVs (`use_original_uv: true`) or starts from an already UV-ready model.
3. **Apply Texture Variant(s) + Optional PBR / Upscale:**
   - For each requested skin, call `tripo_texture_model` with explicit `texture_quality`, `delight: true` (for game lighting), and **EXACTLY ONE** primary reference (`prompt_text`, `image_key`, `image_id`, or `images` — **NEVER** combine `image_key` with `prompt_text`).
   - Pace multiple skin variants sequentially on limited-concurrency plans; chain `tripo_generate_pbr` on **every** variant when PBR was requested, and `tripo_texture_upscale` when upscaling was requested.
4. **Deliver Distinct Results:**
   - Call `tripo_get_model_asset` on every finished `variant_model_id` and present a clean mapping of variant name -> `model_id` -> `model_url` (distinct from the original source).

## Verification Gates

- **Machine Gate:**
  - Model upload PUT MUST use `Content-Type: application/octet-stream` (never `image/*` or `model/*`).
  - `tripo_texture_model` MUST include explicit `texture_quality`, explicit `delight`, and **EXACTLY ONE** reference (`prompt_text` / `image_key` / `image_id` / `images`).
  - If targeting `part_names` in `tripo_texture_model`, verify `parts_known: true` via `tripo_get_model_asset` first.
  - Never call `tripo_texture_model` before `tripo_import_model` reaches `status == "success"`.
- **Approval Gate:**
  - Before launching `>= 3` paid skin variants or 4K/8K (`detailed`/`extreme`) upscaling when unspecified, state the per-variant reference cost and pace submissions within plan concurrency slots.
- **Blocking Gate:**
  - If `tripo_import_model` fails (`status == "failed"`), **STOP** immediately and report the import failure without attempting UV, texturing, or export.

## Pitfalls & Anti-Patterns

- **Passing BOTH `image_key` AND `prompt_text` to `tripo_texture_model`:** Rejected as invalid arguments; supply exactly one primary reference.
- **Running `tripo_generate_pbr` on only 1 of N requested skin variants:** When the user asks for PBR on all variants, run `tripo_generate_pbr` on each textured variant `model_id`.
- **Calling `tripo_create_model_upload_grant` when the user already gave an uploaded `resource_key`:** Go straight to `tripo_import_model`.

## Deliverable & Downstream Handoff

- **Deliver:** A variant table mapping each skin name -> `model_id` -> `model_url` (plus `export_id` / `download_url` if exported).
- **Engine Notes:** When exporting multiple FBX skins for Unity/Blender, use distinct `name` values and `texture_packaging: "embedded"` (or `"zip"` for external material swapping).

## Example Prompt & Expected Outcome

> **User:** *"Import my uploaded sword (`resource_key`, no UVs), unwrap UVs, and create two 2K delighted PBR skins: `'golden royal sword'` and `'dark cursed obsidian sword'`."*
> **Expected flow:** `tripo_import_model` -> `tripo_uv_unwrap` -> Variant 1 (`tripo_texture_model` + `tripo_generate_pbr` + `tripo_get_model_asset`) -> Variant 2 (`tripo_texture_model` + `tripo_generate_pbr` + `tripo_get_model_asset`), returning both distinct variant links.

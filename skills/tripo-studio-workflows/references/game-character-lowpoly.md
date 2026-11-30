# Playbook: Game Character Low-Poly (Smart Mesh)

```text
[Ref Image(s)] -> (1) Smart Mesh Nexus v2 (Quad, Untextured) -> (2) UV Unwrap -> (3) Texture + PBR -> (4) Auto-Rig -> [Low-Poly Game Character]
```

## Quick Overview

- **Best for:** Mobile, Roblox, WebGL, or real-time game characters that need clean quad topology (`5k–25k` quads), clean UV unwrapping **before** texturing, and joint-friendly deformation.
- **Skip if:** You want fast prototype rigging without quad UV stages ([Vibe Coding Playable Character](vibe-coding-playable-character.md)), film closeups ([Film & Hero High-Detail](film-hero-highdetail.md)), or rigid props ([Game Prop & Hard-Surface](game-prop-and-hard-surface.md)).
- **Typical stages:** 4–5 sequential stages (Smart Mesh untextured -> UV Unwrap -> Texture -> PBR -> Rig).

## Goal & Exclusions

Build a clean low-poly quad character with **Tripo Smart Mesh (`Nexus-v2.0-20260801`)**, unwrap UVs before painting textures, add real-time PBR maps, and rig with an engine-matched skeleton.

- **Use when:** Controlled polygon budget, quad deformation loops, and clean UV islands matter.
- **Do NOT use when:** Requested face budget exceeds Nexus v2 limits (`> 25,000` quads or `> 50,000` tris), or the user wants detachable segmented armor pieces.

## Entry State & Resumption

| What you already have | Start at |
| --- | --- |
| Stitched multi-view character sheet (`resource_key` / `image_id`) | Stage 0a (`tripo_split_image` -> verify crop labels -> re-upload before modeling) |
| Single clean front illustration (`image_key` / `image_id`) | Stage 1 (`tripo_image_to_model`, or optional Stage 0b `tripo_generate_multiview_images` if back fidelity matters and host can re-upload) |
| Uploaded multi-view keys (`front` + >= 1 of `left`/`right`/`back`) | Stage 1 (`tripo_multiview_to_model` Smart Mesh) |
| Existing untextured Smart Mesh `model_id` | Stage 2 (`tripo_uv_unwrap`) |
| Existing UV-unwrapped `model_id` | Stage 3 (`tripo_texture_model`) |
| Existing textured, unrigged `model_id` | Stage 4 (`tripo_rig_model`) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Purpose |
| --- | --- | --- | --- |
| 0. Prep Views *(opt.)* | `tripo_split_image` / `tripo_generate_multiview_images` | `model: "default"`; poll `tripo_get_image_task` + `tripo_get_image_asset` | Split sheets or create back/side views (requires re-upload before modeling) |
| 1. Smart Mesh Base | `tripo_image_to_model` / `tripo_multiview_to_model` / `tripo_text_to_model` | `family: "smart_mesh"`, `model_version: "Nexus-v2.0-20260801"`, `quad: true`, `face_limit: 8000–15000`, `texture: false`, optional `symmetry: true` | Clean low-poly quad mesh ready for UVs (omit `pbr`/`texture_quality`/`delight`) |
| 2. UV Unwrap | `tripo_uv_unwrap` | `source_model_id = mesh_model_id` | Generate clean UV islands **before** texturing |
| 3. Texture + PBR | `tripo_texture_model` -> `tripo_generate_pbr` | `texture_quality: "standard"` (2K) or `"detailed"` (4K), `delight: true`, **exactly ONE** reference | Clean game-lit albedo + metallic/roughness/normal maps |
| 4. Rig (+ Retarget) | `tripo_rig_model` (+ optional `tripo_retarget_model`) | `topology: "biped"`, `spec`: `"unity"` / `"unreal"` / `"mixamo"` / `"vrm"` / `"tripo"` | Engine-ready skeleton on the whole character |
| 5. Inspect / Export | `tripo_get_model_asset` (+ optional `tripo_export_model`) | Export only if FBX/OBJ/USDZ or custom axis requested | Deliver verified links |

1. **Generate untextured Smart Mesh (`texture: false`):**
   - Use `family: "smart_mesh"`, `model_version: "Nexus-v2.0-20260801"`, `quad: true`, and explicit `face_limit` (`500`–`25,000` quads; typical mobile/Roblox hero: `8,000`–`15,000`).
   - Omit `pbr`, `texture_quality`, `delight`, `geometry_quality`, and `generate_parts`. Set `symmetry: true` only when requested or clearly symmetric on `Nexus-v2.0-20260801`.
   - *Shortcut:* Only set `texture: true` and skip Stages 2–3 if the user explicitly asks to skip UV unwrapping.
   - Poll `tripo_get_model_task` -> `mesh_model_id`.
2. **Unwrap clean UVs:**
   - Call `tripo_uv_unwrap` (`source_model_id = mesh_model_id`) -> poll to `uv_model_id`.
3. **Texture & PBR:**
   - Call `tripo_texture_model` on `uv_model_id` with explicit `texture_quality`, `delight: true`, and **EXACTLY ONE** reference (`image_key`, `image_id`, `images`, or `prompt_text` — **never** combine `image_key` with `prompt_text`).
   - Poll -> `textured_model_id`. Then call `tripo_generate_pbr` if the engine needs PBR maps -> `pbr_model_id`.
4. **Rig & optional Retarget / Export:**
   - Call `tripo_rig_model` on the whole textured character (`topology: "biped"` or exact creature enum, matching `spec`). Poll -> `rigged_model_id`.
   - Call `tripo_get_model_asset` on `rigged_model_id`. Run `tripo_export_model` only if a non-GLB format (e.g., `format: "fbx"`, `fbx_preset: "blender"`/`"mixamo"`, `texture_packaging: "embedded"`) or specific `export_orientation` was requested.

## Verification Gates

- **Machine Gate:**
  - `texture: false` in Stage 1 MUST omit `pbr`, `texture_quality`, and `delight`; never pass `prompt_text` to `tripo_image_to_model` or `tripo_multiview_to_model`.
  - Enforce `face_limit` within Nexus v2 bounds (`500`–`25,000` quad / `500`–`50,000` tri); never pass HD-only `geometry_quality` or `generate_parts`.
  - `tripo_uv_unwrap` MUST reach `status == "success"` **before** `tripo_texture_model`.
  - `tripo_texture_model` MUST receive **EXACTLY ONE** of `image_key`, `image_id`, `images`, or `prompt_text` (NEVER both `image_key` and `prompt_text`).
  - `tripo_rig_model` MUST use exact MCP `topology` (`biped`, never `humanoid`) on a whole unsegmented model.
- **Approval Gate:**
  - Confirm before using `Nexus-v2.0-20260801` (100 reference base credits) or 4K/8K textures when the user expressed budget sensitivity or left quality tier open.
- **Blocking Gate:**
  - STOP if requested quad count exceeds `25,000` (or tri count exceeds `50,000`) on Nexus v2—present options (lower count vs HD + `tripo_remesh_model`) instead of submitting an invalid job.
  - STOP if `tripo_multiview_to_model` lacks `front` or a second view, or if a generated image cannot be re-uploaded on the current host.

## Pitfalls & Anti-Patterns

- **Passing BOTH `image_key` AND `prompt_text` to `tripo_texture_model`:** Causes immediate `invalid_arguments` rejection; choose ONE reference input only.
- **Texturing before `tripo_uv_unwrap`:** Destroys UV control and wastes texture credits.
- **Using `Nexus-v1.0-20260214` with `quad: true` or `symmetry: true`:** Nexus v1 (P1) supports triangles only and forbids `symmetry`; always use `Nexus-v2.0-20260801` (P2).
- **Running `tripo_segment_model` before rigging:** Segmented models cannot be rigged.

## Deliverable & Downstream Handoff

- **Deliver:** Final `rigged_model_id`, face/topology settings, `model_url` (plus `export_id` / `download_url` if exported), and any retarget `animations[]` clips.
- **Engine Notes:** Pivot defaults to bottom-center; set `export_orientation` only when your engine requires a custom forward axis.

## Example Prompt & Expected Outcome

> **User:** *"Turn my uploaded A-pose hero image (`image_key`) into a mobile Unity low-poly character under 12,000 quads, unwrap UVs before applying a 2K delighted texture from the image + PBR, and add a Unity biped rig."*
> **Expected flow:** `tripo_image_to_model` (`smart_mesh`, `Nexus-v2.0-20260801`, `quad: true`, `face_limit: 11000`, `texture: false`) -> `tripo_uv_unwrap` -> `tripo_texture_model` (`image_key` ONLY, `texture_quality: "standard"`, `delight: true`) -> `tripo_generate_pbr` -> `tripo_rig_model` (`topology: "biped"`, `spec: "unity"`) -> `tripo_get_model_asset`.

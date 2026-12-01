# Playbook: Game Character Low-Poly (Smart Mesh)

```text
[Ref Image(s)] -> (1) Smart Mesh Nexus v2 (Untextured Quad) -> (2) UV Unwrap -> (3) Texture + PBR -> (4) Auto-Rig -> [Low-Poly Game Character]
```

## Quick Overview

- **Best for:** Mobile, Roblox, WebGL, or real-time game characters needing clean quad deformation loops (`5k–25k` quads) and explicit UV unwrapping before texturing.
- **Skip if:** You want fast 1-step textured prototyping ([Vibe Coding Playable Character](vibe-coding-playable-character.md)), >25k-quad film sculpts ([Film & Hero High-Detail](film-hero-highdetail.md)), or static props ([Game Prop & Hard-Surface](game-prop-and-hard-surface.md)).
- **Typical stages:** 4–5 sequential stages (Smart Mesh untextured -> UV Unwrap -> Texture -> PBR -> Rig), skipping stages already satisfied.

## Goal & Exclusions

Build a clean low-poly quad character with **Smart Mesh (`Nexus-v2.0-20260801`)**, unwrap UVs before painting when starting untextured, apply delighted game textures + PBR, and rig with an engine-matched skeleton.
- **Use when:** Explicit polygon budget, quad deformation topology, and controlled UV layout matter.
- **Do NOT use when:** Face budget exceeds Nexus v2 (`> 25,000` quads / `> 50,000` tris) or segmented armor parts are required.

## Entry State & Resumption

| Verified input you already have | Resume at |
| --- | --- |
| Stitched 3/4-view turnaround sheet (`resource_key` / `image_id`) | Stage 0 (`tripo_split_image` -> download & re-upload distinct views via `tripo_create_image_upload_grant`) |
| Single clean front illustration (`image_key` / `image_id`) | Stage 1 (`tripo_image_to_model` directly—do not proactively add `tripo_generate_multiview_images`) |
| Uploaded distinct multi-view keys (`front` + >= 1 of `left`/`right`/`back`) | Stage 1 (`tripo_multiview_to_model` Smart Mesh) |
| Existing untextured `model_id` / UV-ready `model_id` / textured whole `model_id` | Stage 2 (`tripo_uv_unwrap`) / Stage 3 (`tripo_texture_model`, skip UV) / Stage 4 (`tripo_rig_model` directly) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Execution Notes |
| --- | --- | --- | --- |
| 0. Split Sheet *(sheet only)* | `tripo_split_image` | `model: "default"`; poll `tripo_get_image_task` + `tripo_get_image_asset` | Never pass a stitched sheet straight to `tripo_image_to_model`; re-upload split views via grant before Stage 1 (pause with `download_url`s if host cannot PUT) |
| 1. Smart Mesh Base | `tripo_image_to_model` / `tripo_multiview_to_model` / `tripo_text_to_model` | `family: "smart_mesh"`, `model_version: "Nexus-v2.0-20260801"`, `quad: true`, `face_limit: 8000–15000`, `texture: false`, opt. `symmetry: true` | Omit `pbr`, `texture_quality`, `delight`, `geometry_quality`, `generate_parts` (*shortcut:* if direct texturing requested, set `texture: true` and skip Stages 2–3) |
| 2. UV Unwrap *(if needed)* | `tripo_uv_unwrap` | `source_model_id = mesh_model_id` | Finish UV unwrap before final `tripo_texture_model`; skip if reusing valid UVs |
| 3. Texture + PBR | `tripo_texture_model` -> `tripo_generate_pbr` | `texture_quality: "standard"` (2K) or `"detailed"` (4K), `delight: true`, **EXACTLY ONE** reference (opt. `texture_alignment: "original_image"`) | Never combine `image_key`/`image_id` with `prompt_text` |
| 4. Rig & Export | `tripo_rig_model` -> `tripo_get_model_asset` (+ opt. `tripo_export_model`) | `topology: "biped"` (never `"humanoid"`), `spec`: `"unity"` / `"unreal"` / `"mixamo"` / `"vrm"` / `"tripo"` | Export (`fbx` with `texture_packaging: "embedded"`, plus `fbx_preset` when targeting `"blender"`/`"mixamo"`/`"3dsmax"`) only when non-GLB or custom orientation is requested |

## Verification Gates

- **Machine Gate:** Omit `pbr`/`texture_quality`/`delight` when `texture: false`; never pass `prompt_text` to image/multiview modeling; keep Nexus v2 within `500–25,000` (quad) / `500–50,000` (tri); pass **EXACTLY ONE** texture reference (`image_key` XOR `image_id` XOR `images` XOR `prompt_text`); never block rigging on skipped standalone UV/texture/PBR stages.
- **Approval Gate:** Confirm before `Nexus-v2.0-20260801` (~100 reference credits) or unspecified 4K/8K textures when budget-sensitive.
- **Blocking Gate:** **Stop upfront BEFORE Step 1 (never run `tripo_segment_model` first!)** if the user asks to split/segment clothing/armor AND rig that model (offer whole rigged mesh vs segmented static parts; build detachable weapons/tools as separate static props), OR requests finger-grasping / eye / tongue / 78-bone facial rigs, OR exceeds `25,000` quads / `50,000` tris on Nexus v2 (offer <=25k Smart Mesh vs HD + `tripo_remesh_model`). Stop before `tripo_multiview_to_model` if `front` or a second view is missing, if the same image key is duplicated across view slots (quality guard against corrupted multi-view reconstruction), or if generated/split views cannot be re-uploaded.

## Pitfalls & Anti-Patterns

- **Combining `image_key` + `prompt_text` on `tripo_texture_model` or unwrapping UVs after texturing:** Both waste work or fail schema validation.
- **Using `Nexus-v1.0-20260214` with `quad: true` / `symmetry: true`, or segmenting before rigging:** Nexus v1 is tri-only without symmetry; segmented models cannot be rigged.

## Deliverable & Downstream Handoff

- **Deliver:** Final `rigged_model_id`, topology/face settings, `model_url` (plus `export_id` / `download_url` if exported), and any standalone `animations[]`.
- **Engine Notes:** Bottom-center pivot by default; set `export_orientation` only when a custom forward axis is needed.

## Example Prompt & Expected Outcome

> **User:** *"Turn my uploaded A-pose hero image (`image_key`) into a mobile Unity low-poly character under 12,000 quads, unwrap UVs before applying a 2K delighted texture from the image + PBR, and add a Unity biped rig."*
> **Expected flow:** `tripo_image_to_model` (`smart_mesh`, `Nexus-v2.0-20260801`, `quad: true`, `face_limit: 11000`, `texture: false`) -> `tripo_uv_unwrap` -> `tripo_texture_model` (`image_key` ONLY, `texture_quality: "standard"`, `delight: true`) -> `tripo_generate_pbr` -> `tripo_rig_model` (`topology: "biped"`, `spec: "unity"`) -> `tripo_get_model_asset`.

---
name: tripo-studio-workflows
description: Playbooks and verification gates for end-to-end or resumed 2+ step Tripo Studio MCP 3D workflows: playable animated characters, mobile/Roblox low-poly Smart Mesh (Nexus v2), game props and high-to-low baking (Smart Low Poly), film/hero quad remesh and image/texture upscaling, 3D-printable STL/3MF figurines, local mesh upload/import/copy/retexture/PBR variants, multi-asset scenes with Blender/Unity/Unreal/Three.js, and pipeline diagnostics (limit checks, parts_known, generated-image re-upload, submission_unknown, concurrency caps, expired animation links, empty MCP vs web library). Load for any multi-stage production goal, resumed chain, engine/print/import/retexture workflow, or troubleshooting/gate question; skip only for plain single-tool status/list/preset/cancel lookups or credit-only questions.
---

# Tripo Studio MCP Workflows

Production playbooks for chaining **Tripo Studio MCP** tools into verified end-to-end 3D pipelines. Designed to ship side-by-side with `tripo-studio-mcp` in the same skill package:

- **`tripo-studio-mcp`** is the contract for individual tool schemas, uploads, idempotency, credits, and safety.
- **`tripo-studio-workflows`** adds **multi-stage recipes, verification gates, and engine/slicer handoffs** mapped strictly to the 39 connected MCP tools.

Resolve every reference link to an absolute `file_path` inside the installed `tripo-studio-workflows` directory, and load **only** the playbook matching the user's goal.

## 1. Choose a Playbook

Classify requests in order: **Production Goal -> Asset Type -> Topology/Quality Route -> Verified Starting State**.

| If you want to... | Best for | Playbook (load on demand) |
| --- | --- | --- |
| Ship a moving game character fast (Three.js, Unity, Unreal, Godot, Vibe Coding) | Playable characters & animated creatures | [Vibe Coding Playable Character](references/vibe-coding-playable-character.md) |
| Build a lightweight low-poly rigged character (`smart_mesh` quads + clean UVs) | Mobile, Roblox, WebGL humanoid characters | [Game Character Low-Poly](references/game-character-lowpoly.md) |
| Create a game-ready prop, weapon, vehicle, or high-to-low baked asset | Rigid props, detachable parts, vehicles | [Game Prop & Hard-Surface](references/game-prop-and-hard-surface.md) |
| Produce a closeup hero model or clean quad sculpt base (4K/8K + PBR + DCC FBX) | Film closeups, Blender/Maya/ZBrush heroes | [Film & Hero High-Detail](references/film-hero-highdetail.md) |
| Prepare a 3D-printable figurine or multi-color Bambu AMS model (`stl` / `3mf`) | Miniatures, figurines, physical prints | [Print-Ready Figurine](references/print-ready-figurine.md) |
| Reskin an existing model, create skin variants, or import a local mesh to texture | Existing `model_id` or local GLB/FBX/OBJ/STL | [Retexture & Skin Variants](references/retexture-and-skin-variants.md) |
| Assemble a multi-object 3D scene or chain with Blender / Unity / Unreal MCP | Environments, prop packs, game slices | [Multi-Asset Scene & DCC](references/multi-asset-scene-and-dcc.md) |
| Diagnose failed/blocked runs, expired links, empty MCP lists, or concurrency caps | Pipeline errors, recovery, link refresh | [Diagnostics & Recovery Playbook](references/diagnostics-and-recovery-playbook.md) |

**Atomic Bypass Rule:** If the user asks only for one read (`tripo_get_model_asset`, `tripo_get_model_task`, `tripo_list_*`), a credit-only question, or a single write with all IDs/args already specified, skip workflow playbooks and execute directly under `tripo-studio-mcp`.

## 2. Universal Verification Invariants

Every playbook enforces the same verifiable contract before any paid write:

1. **Resume from verified state (`satisfied | required | blocked`).** Never regenerate an image, model, UV, or rig the user already supplied as a verified ID. Query `tripo_get_model_asset` only when required facts (e.g., `parts_known`, `part_names`, `animations[]`) are missing.
2. **Enforce Stage Gates:**
   - **Machine Gates (hard preconditions):**
     - **Modeling `prompt_text` scope:** Pass `prompt_text` ONLY to `tripo_text_to_model` (never to `tripo_image_to_model` or `tripo_multiview_to_model`).
     - **Untextured modeling (`texture: false`):** Completely **omit** `pbr`, `texture_quality`, and `delight`.
     - **Family-exclusive fields:** `symmetry` is ONLY for `smart_mesh` `Nexus-v2.0-20260801`; `geometry_quality` and `generate_parts` are **HD-only** (`v3.1-20260211` / `v3.0-20250812` / `v2.5-20250123`).
     - **Generated image handoff:** `tripo_image_to_model` and `tripo_multiview_to_model` require upload-backed inputs; generated images from `tripo_upscale_image` / `tripo_split_image` / `tripo_generate_multiview_images` must be downloaded and re-uploaded via `tripo_create_image_upload_grant` (if the host cannot PUT bytes, pause and hand off the download URL).
     - **UV before texture, texture+PBR before rig:** Always finish `tripo_uv_unwrap` before `tripo_texture_model`, and finish `tripo_texture_model` + `tripo_generate_pbr` **before** calling `tripo_rig_model`.
     - **Texture single-reference XOR:** Pass **EXACTLY ONE** of `image_key`, `image_id`, `images`, or `prompt_text` to `tripo_texture_model` — **never** combine `image_key`/`image_id` with `prompt_text`.
     - **Whole vs segmented topology:** `tripo_remesh_model` requires an **untextured, unsegmented** whole model (`face_limit` 500–50,000). `tripo_smart_low_poly_model` and `tripo_complete_model` require `parts_known: true` and authoritative `part_names` from `tripo_get_model_asset`.
     - **Rigging & retargeting:** Run `tripo_rig_model` ONLY on a whole, unrigged, unsegmented model with exact MCP `topology` (`biped` — never `humanoid` — plus `quadruped`, `hexapod`, `octopod`, `avian`, `serpentine`, `aquatic`, `others`) and `spec` (`tripo`, `mixamo`, `actorcore`, `unity`, `unreal`, `vrm`). Look up preset IDs via `tripo_list_motion_presets`.
   - **Approval Gates:** Confirm before splitting an unsplit model (`tripo_segment_model`), launching large batches (`>= 4` assets), or upgrading to 4K/8K (`detailed`/`extreme`) when unspecified.
   - **Blocking Gates:** Stop immediately on missing required views, `parts_known: false`, `entitlement_rejected`, `insufficient_balance`, `concurrency_limit_reached`, or `admission_unconfirmed: true` without guessing workarounds.
3. **Pace concurrency & poll to terminal state.** Dependent stages run sequentially; poll `tripo_get_model_task` / `tripo_get_image_task` to `status == "success"` before chaining outputs. Respect plan concurrency slots (e.g., 1 active task on Basic).
4. **Deliver exact artifacts honestly:**
   - **Static/rigged models:** Deliver `tripo_get_model_asset.model_url` (run `tripo_export_model` only when format/orientation conversion is requested).
   - **Retarget animations:** Deliver `task.retarget_result.download_url` and/or `tripo_get_model_asset.animations[]`. **Export never bakes retarget animations** into the mesh; clips are standalone skeleton-only files. To refresh expired clips with only `rigged_model_id`, call `tripo_get_model_asset(model_id)` directly at **0 credits**.
   - **Library isolation & limits:** Models created via MCP stay isolated from the Studio web UI library (an empty `tripo_list_model_assets` does not mean wrong OAuth account). Never promise unsupported operations (slicing, watertight guarantees, wall thickening, print supports, skin-weight painting).

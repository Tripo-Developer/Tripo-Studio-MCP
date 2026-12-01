---
name: tripo-studio-workflows
description: >-
  Playbooks and upfront verification gates for Tripo Studio MCP 3D workflows:
  playable animated characters, Smart Mesh (Nexus v2) face-limit & multiview
  checks, game props and Smart Low Poly baking, film/hero quad remesh and image
  upscaling, 3D-printable STL/3MF figurines, local mesh upload-grant/import,
  retexture/alignment/PBR variants, FBX/OBJ/GLB export packaging & texture_size
  gates, multi-asset Blender/Unity/Unreal/Three.js scenes, and error/recovery
  diagnostics (parts_known, rig/facial/finger limits, submission_unknown,
  concurrency_limit_reached, entitlement_rejected, expired clips, empty MCP vs
  web library). Load BEFORE any 3D generation, multiview, upload/import,
  post-processing, texturing, rigging, export, multi-step chain, or recovery/gate
  task; skip ONLY for plain single read-only status/asset/list/preset lookups,
  task cancel, or credit-only questions.
---

# Tripo Studio MCP Workflows

Production playbooks for chaining **Tripo Studio MCP** tools into verified end-to-end 3D pipelines alongside `tripo-studio-mcp`:
- **`tripo-studio-mcp`** defines individual tool schemas, uploads, idempotency, credits, and safety.
- **`tripo-studio-workflows`** provides **multi-stage recipes, upfront verification gates, and engine/slicer handoffs** across the 39 connected MCP tools.

Resolve reference links inside the installed `tripo-studio-workflows` directory and load **only** the playbook matching the user's goal.

## 1. Choose a Playbook

Classify in order: **Production Goal -> Asset Type -> Topology/Quality Route -> Verified Starting State**.

| If you want to... | Best for | Playbook (load on demand) |
| --- | --- | --- |
| Ship a moving game character fast (Three.js, Unity, Unreal, Godot, Vibe Coding) | Playable characters & animated creatures | [Vibe Coding Playable Character](references/vibe-coding-playable-character.md) |
| Build a lightweight low-poly rigged character (`smart_mesh` quads + clean UVs) | Mobile, Roblox, WebGL humanoid characters | [Game Character Low-Poly](references/game-character-lowpoly.md) |
| Create a game-ready prop, weapon, vehicle, or high-to-low baked asset | Rigid props, detachable parts, vehicles | [Game Prop & Hard-Surface](references/game-prop-and-hard-surface.md) |
| Produce a closeup hero model or clean quad sculpt base (4K/8K + PBR + DCC FBX) | Film closeups, Blender/Maya/ZBrush heroes | [Film & Hero High-Detail](references/film-hero-highdetail.md) |
| Prepare a 3D-printable figurine or multi-part Bambu Studio / slicer model (`stl` / `3mf`) | Miniatures, figurines, physical prints | [Print-Ready Figurine](references/print-ready-figurine.md) |
| Reskin an existing model, create skin variants, or import a local mesh to texture | Existing `model_id` or local GLB/FBX/OBJ/STL | [Retexture & Skin Variants](references/retexture-and-skin-variants.md) |
| Assemble a multi-object 3D scene or chain with Blender / Unity / Unreal MCP | Environments, prop packs, game slices | [Multi-Asset Scene & DCC](references/multi-asset-scene-and-dcc.md) |
| Diagnose failed/blocked runs, expired links, empty MCP lists, or concurrency caps | Pipeline errors, recovery, link refresh | [Diagnostics & Recovery Playbook](references/diagnostics-and-recovery-playbook.md) |

**Atomic Bypass Rule:** For a single read (`tripo_get_model_asset`, `tripo_get_model_task`, `tripo_list_*`), credit-only question, or fully specified single write, skip playbooks and execute directly under `tripo-studio-mcp`.

## 2. Universal Verification Invariants

1. **Resume from verified state & non-destructive IDs (`satisfied | required | blocked`).** Never regenerate an existing verified image, model, UV, or rig. Post-processing (`remesh`, `segment`, `smart_low_poly`, `uv_unwrap`, `texture`, `rig`) mints a new `model_id` without modifying the source `model_id` (deliver both IDs if keeping the HD source; call `tripo_copy_model` only when an explicit copy is requested). Read `tripo_get_model_asset` only when missing facts (`part_names`, `animations[]`) are required.
2. **Stage ordering:** Reuse existing usable UVs, textures, and PBR maps. When rebuilding UVs, finish `tripo_uv_unwrap` before final `tripo_texture_model`; when running texturing/PBR and rigging in the same pipeline, complete `tripo_texture_model` -> `tripo_generate_pbr` before `tripo_rig_model`. `tripo_rig_model` itself requires only a whole, unrigged, unsegmented model (never block rigging on skipped standalone UV/texture/PBR steps).
3. **Validate the entire plan upfront BEFORE Step 1 write:**
   - **Machine Gates (hard preconditions—never submit out-of-range calls to let the server fail):**
     - **Disjoint plan (`Whole Rigged Mesh` vs `Segmented Static Parts`):** Never run `tripo_segment_model` on a mesh also slated for `tripo_rig_model`—stop before Step 1 and ask which branch to keep (build equippable weapons/rods/tools as separate static props).
     - **Modeling `prompt_text`, untextured mode & bounds:** Pass `prompt_text` ONLY to `tripo_text_to_model`. When `texture: false`, omit `pbr`, `texture_quality`, and `delight`. `symmetry` is exclusive to `Nexus-v2.0-20260801`; `geometry_quality` (`"standard"`/`"detailed"`) is exclusive to HD `v3.1-20260211`; `generate_parts` (requires `texture: false` + explicit `segmentation_granularity`) is HD-only (`v3.1-20260211` / `v3.0-20250812` / `v2.5-20250123`). Enforce `face_limit` upfront: `Nexus-v2.0-20260801` (`500–25,000` quad [default] / `500–50,000` tri), `Nexus-v1.0-20260214` (`500–20,000` tri only), HD (`500–50,000` quad / up to `1M–2M` tri).
     - **Multi-view & generated-image handoff:** Never feed a stitched turnaround sheet directly to `tripo_image_to_model` (`tripo_split_image` first). On `tripo_multiview_to_model` and `tripo_texture_model.images`, supply `front` + >= 1 additional view, and keep **distinct images per view slot** as a reconstruction quality guard (avoid passing one duplicate key into two view slots). Download and re-upload generated/split/upscaled images via `tripo_create_image_upload_grant` before modeling (pause with `download_url` if the host cannot PUT bytes).
     - **Texture single-reference XOR & alignment:** Pass **EXACTLY ONE** of `image_key`, `image_id`, `images`, or `prompt_text` to `tripo_texture_model`; set `texture_alignment: "original_image"` when strict fidelity to an approved reference illustration is requested.
     - **Whole vs part operations:** `tripo_remesh_model` requires an untextured, unsegmented, unrigged whole model (`500–50,000`). `tripo_smart_low_poly_model` requires `parts_known: true` and verified `part_names`. For `tripo_complete_model` (complete/fill/cap part geometry): omit `part_names` for all parts (never block on `parts_known: false`); pass verified `part_names` from `parts_known: true` for selected parts and stop if unavailable without guessing or expanding to all parts.
     - **Rigging & export sum-types:** `tripo_rig_model` builds body locomotion skeletons only (stop upfront on custom 78-bone facial/eye/tongue or individual-finger rigs) with exact `topology` (`biped`—never `humanoid`—`quadruped`, `hexapod`, `octopod`, `avian`, `serpentine`, `aquatic`, `others`) and `spec` (`tripo`, `mixamo`, `actorcore`, `unity`, `unreal`, `vrm`); look up preset motion IDs via `tripo_list_motion_presets`. On `tripo_export_model`, `texture_size` allows `{512, 1024, 2048, 4096, 8192}` only (stop upfront if `< 512`); `texture_packaging` is required on `fbx` (`"embedded"`/`"zip"`, passing explicit `fbx_preset` when targeting `"blender"`, `"mixamo"`, or `"3dsmax"` and omitting `fbx_preset` for generic/Unity/Unreal FBX) and `obj` (textured OBJ = `"zip"`), and forbidden on `glb`, `stl`, `usdz`, `3mf`.
   - **Approval Gates:** Confirm before `tripo_segment_model` on an unsplit model, large batches (`>= 4` assets), or unspecified 4K/8K upgrades.
   - **Blocking Gates:** Stop writes upfront on limit/compatibility violations, `entitlement_rejected`, `insufficient_balance`, `concurrency_limit_reached`, `admission_unconfirmed: true`, or missing required `parts_known: true`. On `action: "recover_task"`, read the original submission via original `task_id` or `{creation_tool, idempotency_key}` first (never `tripo_list_active_model_tasks` alone or a new key): after definite rejections (`concurrency_limit_reached`, `entitlement_rejected`, `insufficient_balance`), report and end without completion polling; after timeout/unknown outcome, poll completion only if recovered and authorized.
4. **Pace concurrency & deliver honestly:** Poll `tripo_get_model_task` / `tripo_get_image_task` to `status == "success"` within plan concurrency caps (`1` on Basic). Deliver `model_url` (export only when requested) plus standalone `animations[]` / `retarget_result.download_url` (**`tripo_export_model` never bakes retarget animations**; refresh expired clips via `tripo_get_model_asset(rigged_model_id)` at **0 credits**; retry fresh signed URLs returning HTTP 403 once with HTTP/2 `curl --disable --http2 --fail` and zero MCP auth headers). MCP assets are isolated from the Studio web UI library; never promise targeted semantic/color splitting, watertight closure, wall thickening, supports, or weight painting.

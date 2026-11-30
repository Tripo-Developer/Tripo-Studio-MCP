# Playbook: Vibe Coding Playable Animated Character

```text
[Text / Image] -> (1) Generate Textured Character -> (2) Auto-Rig -> (3) List Presets / Text-to-Motion -> (4) Retarget -> [Rigged Mesh + Standalone Clips]
```

## Quick Overview

- **Best for:** Getting a moving, playable 3D character into Three.js, Unity, Unreal, Godot, or a Vibe Coding prototype in the shortest verified path.
- **Skip if:** You need strict low-poly quad topology with custom UVs ([Game Character Low-Poly](game-character-lowpoly.md)) or a 3D-printable solid figurine ([Print-Ready Figurine](print-ready-figurine.md)).
- **Typical stages:** 3–4 sequential stages (Generate -> Rig -> Retarget -> Deliver `model_url` + `animations[]`).

## Goal & Exclusions

Produce a textured, rigged 3D character plus one or more ready-to-download animation clips (`idle`, `walk`, `run`, `attack`, or custom text motion) for real-time game engines and interactive web demos.

- **Use when:** Speed to a playable animated prototype matters most.
- **Do NOT use when:** The user requires detachable/segmented armor parts (segmented models cannot be rigged), custom quad remesh sculpting, or 3D printing.

## Entry State & Resumption

Resume from the latest verified artifact—never regenerate stages that already succeeded:

| What you already have | Start at |
| --- | --- |
| Text prompt only | Stage 1 (`tripo_text_to_model`, `texture: true`) |
| Single clean A-pose / T-pose upload (`image_key` / `image_id`) | Stage 1 (`tripo_image_to_model`, `texture: true`) |
| Existing textured, unrigged `model_id` | Stage 2 (`tripo_rig_model`) |
| Existing rigged `model_id` | Stage 3 (preset lookup / motion gen + `tripo_retarget_model`) |
| Rigged `model_id` or retarget `task_id` with expired download link | Stage 4 (`tripo_get_model_asset` or `tripo_get_model_task`, **0 credits**) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Purpose |
| --- | --- | --- | --- |
| 1. Base Character | `tripo_text_to_model` or `tripo_image_to_model` | `family: "hd"`, `model_version: "v3.1-20260211"`, `texture: true`, `pbr: true`, `texture_quality: "standard"` | Fast textured whole character (or `smart_mesh` `Nexus-v2.0-20260801` if low-poly requested) |
| 2. Auto-Rig | `tripo_rig_model` | `topology: "biped"` (or creature enum), `spec`: `"unity"` / `"unreal"` / `"mixamo"` / `"vrm"` / `"tripo"` | Attach engine-matched skeleton to whole mesh |
| 3. Motion + Retarget | `tripo_list_motion_presets` (or `tripo_text_to_motion`) -> `tripo_retarget_model` | `motion_source: "preset"` (or `"user_generated"`), exact `motion_id` | Bind each requested animation clip to `rigged_model_id` |
| 4. Collect & Export | `tripo_get_model_asset` (+ optional `tripo_export_model`) | Read `model_url` + `animations[]`; export ONLY if format conversion requested | Deliver BOTH rigged mesh and every standalone clip |

1. **Generate textured base character** (skip if `model_id` exists):
   - For text prompts, guide toward a single full-body character in a clean neutral A-pose or T-pose, arms clear of torso, no fused props or floor base.
   - Poll `tripo_get_model_task` until `status == "success"` -> capture `base_model_id = task.model_ids[0]`.
2. **Auto-rig the character** (skip if already rigged):
   - Call `tripo_rig_model` (`source_model_id = base_model_id`) with exact MCP `topology` (`biped`, `quadruped`, `hexapod`, `octopod`, `avian`, `serpentine`, `aquatic`, `others`) and target engine `spec` (`mixamo` or `tripo` for Three.js/Godot/Blender; `unity`/`unreal`/`vrm` when targeting those engines).
   - Poll `tripo_get_model_task` -> `rigged_model_id = task.model_ids[0]`.
3. **Acquire motion & retarget** (one clip at a time on Basic/limited concurrency):
   - **Standard motions (`idle`, `walk`, `run`, `jump`, `attack`):** Call `tripo_list_motion_presets` with matching `topology`, pick the exact returned `motion_id`, and call `tripo_retarget_model` (`source_model_id = rigged_model_id`, `motion_source: "preset"`).
   - **Custom choreography:** Call `tripo_text_to_motion` with ordered `segments` (`[{prompt, duration}]`), poll `tripo_get_model_task` -> `task.motion_id`, then call `tripo_retarget_model` (`motion_source: "user_generated"`).
   - Poll each retarget task to `status == "success"` and capture `task.retarget_result.download_url`.
4. **Collect & deliver BOTH mesh+rig and animation clips:**
   - Call `tripo_get_model_asset` on `rigged_model_id` to retrieve `model_url` (rigged mesh + skeleton) AND `animations[]` (`task_id`, `animation_clip`, 24h signed `download_url`, `expires_at`).
   - Run `tripo_export_model` **only** when the user explicitly requests FBX/OBJ/USDZ conversion (e.g., `format: "fbx"`, `fbx_preset: "blender"` or `"mixamo"`, `texture_packaging: "embedded"`).

## Verification Gates

- **Machine Gate:**
  - Never pass `prompt_text` to `tripo_image_to_model`.
  - Never call `tripo_rig_model` before Stage 1 reaches `status == "success"`, and never pass `topology: "humanoid"` (use `topology: "biped"`).
  - Never invent preset IDs—look them up via `tripo_list_motion_presets` unless the user gave an explicit ID.
  - Confirm BOTH `model_url` (rigged mesh) AND every requested clip's `download_url` exist before claiming the character is animated and playable.
- **Approval Gate:**
  - For large animation packs (`> 5` clips), state the reference estimate (~10 credits per retarget) and pace submissions within plan concurrency slots.
- **Blocking Gate:**
  - If `tripo_rig_model` fails or returns `entitlement_rejected`, deliver the verified static `base_model_id` + `model_url` and stop dependent retargeting.

## Pitfalls & Anti-Patterns

- **Claiming `tripo_export_model` bakes retarget animations into the mesh:** Export outputs geometry + skeleton ONLY. Always deliver standalone skeleton-only clips from `task.retarget_result.download_url` / `tripo_get_model_asset.animations[]`.
- **Running `tripo_segment_model` before rigging:** Segmented models cannot be rigged.
- **Re-running `tripo_retarget_model` when a clip URL expires:** Call `tripo_get_model_asset(rigged_model_id)` directly (0 credits) to refresh all `animations[]` links—even without the original retarget `task_id`.

## Deliverable & Downstream Handoff

- **Deliver:** `rigged_model_id`, rigged `model_url` (plus `export_id` / `download_url` if exported), and a list of every animation clip (`task_id`, `animation_clip`, signed `download_url`, `expires_at`).
- **Engine Handoff:** Load the rigged mesh first in Three.js / Unity / Unreal / Godot / Blender, then bind each standalone animation clip to its matching skeleton. If an older loader rejects Meshopt-compressed GLB, decode via `gltf-transform copy` or `gltf-transform dequantize`. Save files locally (MCP models do not appear in the Studio web library).

## Example Prompt & Expected Outcome

> **User:** *"Build a playable sci-fi knight in T-pose for my Three.js game with a Mixamo rig plus preset idle and walk animations."*
> **Expected flow:** `tripo_text_to_model` (`hd`, `v3.1-20260211`, `texture: true`) -> `tripo_rig_model` (`topology: "biped"`, `spec: "mixamo"`) -> `tripo_list_motion_presets` (`biped`) -> `tripo_retarget_model` (idle, then walk) -> `tripo_get_model_asset` returning both the rigged GLB `model_url` and both standalone clip `download_url`s (no redundant `tripo_export_model`).

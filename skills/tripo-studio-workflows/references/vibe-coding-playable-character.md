# Playbook: Vibe Coding Playable Animated Character

```text
[Text / Image] -> (1) Low-Poly Smart Mesh (Textured) -> (2) Auto-Rig -> (3) Presets / Text-to-Motion -> (4) Retarget -> [Rigged Mesh + Standalone Clips]
```

## Quick Overview

- **Best for:** Getting a moving, playable 3D character into Three.js, Unity, Unreal, Godot, or a Vibe Coding prototype in the shortest verified path (low-poly Smart Mesh default).
- **Skip if:** You need separate UV unwrap + custom retexturing ([Game Character Low-Poly](game-character-lowpoly.md)) or a 3D-printable figurine ([Print-Ready Figurine](print-ready-figurine.md)).
- **Typical stages:** 3–4 sequential stages (Generate -> Rig -> Retarget -> Deliver `model_url` + standalone `animations[]`).

## Goal & Exclusions

Produce a textured, rigged 3D character plus ready-to-download standalone animation clips (`idle`, `walk`, `run`, `attack`, or custom text motion) for real-time engines.
- **Use when:** Speed to a lightweight playable animated character matters most.
- **Do NOT use when:** Detachable/segmented parts (unriggable), facial/finger-grasping rigs, or physical 3D prints are required.

## Entry State & Resumption

| Verified input you already have | Resume at |
| --- | --- |
| Text prompt or clean A/T-pose upload (`image_key` / `image_id`) | Stage 1 (`tripo_text_to_model` or `tripo_image_to_model`, Smart Mesh `texture: true`) |
| Existing textured, unrigged whole `model_id` | Stage 2 (`tripo_rig_model` directly—never regenerate or force UV/retexture/PBR) |
| Existing rigged `model_id` | Stage 3 (preset lookup / `tripo_text_to_motion` -> `tripo_retarget_model`) |
| Rigged `model_id` or retarget `task_id` with expired link | Stage 4 (`tripo_get_model_asset` or `tripo_get_model_task`, **0 credits**) |

## Canonical MCP Pipeline

| Stage | Tool(s) | Key Settings | Execution Notes |
| --- | --- | --- | --- |
| 1. Base Character | `tripo_text_to_model` or `tripo_image_to_model` | **Default:** `family: "smart_mesh"`, `model_version: "Nexus-v2.0-20260801"`, `quad: true`, `face_limit: 10000` (always explicit—omitted defaults to `500`), `texture: true`, `pbr: true`, `texture_quality: "standard"` (omit HD-only `geometry_quality`/`generate_parts`). **Explicit HD:** `family: "hd"`, `model_version: "v3.1-20260211"`, `texture: true`, `pbr: true`, `texture_quality: "standard"` | Prompt for neutral A/T-pose with arms clear and no fused props/floor; never claim HD models are universally unriggable |
| 2. Auto-Rig | `tripo_rig_model` | `topology: "biped"` (or exact creature enum, never `"humanoid"`), `spec`: `"mixamo"` / `"tripo"` / `"unity"` / `"unreal"` / `"vrm"` | Poll `tripo_get_model_task` to `success` -> `rigged_model_id` |
| 3. Motion + Retarget | `tripo_list_motion_presets` (or `tripo_text_to_motion`) -> `tripo_retarget_model` | Preset: lookup exact `motion_id` -> `motion_source: "preset"`. Custom: `segments: [{prompt, duration}]` -> `motion_source: "user_generated"` | Serialize clips on 1-slot Basic plans; capture `retarget_result.download_url` |
| 4. Collect & Export | `tripo_get_model_asset` (+ optional `tripo_export_model`) | Read `model_url` + `animations[]`; export (`format: "fbx"`, `texture_packaging: "embedded"`, plus explicit `fbx_preset` if targeting `"blender"`/`"mixamo"`/`"3dsmax"`) **only** if requested | Deliver BOTH rigged mesh URL and every standalone clip URL |

## Verification Gates

- **Machine Gate:** Never pass `prompt_text` to `tripo_image_to_model`; keep Nexus v2 `face_limit` within `500–25,000` (quad) / `500–50,000` (tri) without HD-only fields; never invent motion preset IDs; verify both `model_url` and every clip `download_url` before claiming completion.
- **Approval Gate:** Confirm before `Nexus-v2.0-20260801` (~100 reference base credits) under tight budget constraints or animation packs `> 5` clips (~10 reference credits each).
- **Blocking Gate:** **Stop upfront before Step 1** if the user asks to split/segment clothing or armor AND rig the same character (offer whole rigged character vs segmented static parts, or build handheld gear as a separate static prop), OR requests custom 78-bone facial/eye/tongue or individual finger-grasping bones. On `entitlement_rejected` (first reading the original submission record if `action == "recover_task"`), report the exact rejected tier/family and ask whether to switch to `hd` (`v3.1-20260211`) or stop (never promise Studio trials or switch silently); if `tripo_rig_model` fails, deliver the static `base_model_id` + `model_url` and stop retargeting.

## Pitfalls & Anti-Patterns

- **Claiming `tripo_export_model` bakes retarget animations:** Export outputs mesh + skeleton ONLY; retarget clips are standalone skeleton-only files.
- **Segmenting before rigging or rebuilding a ready `model_id`:** Segmented meshes cannot be rigged; resume existing whole textured models directly at `tripo_rig_model`.
- **Re-running paid retargeting on expired links:** Refresh `animations[]` at **0 credits** via `tripo_get_model_asset(rigged_model_id)`.

## Deliverable & Downstream Handoff

- **Deliver:** `rigged_model_id`, rigged `model_url` (plus `export_id` / `download_url` if exported), and every standalone clip (`task_id`, `animation_clip`, `download_url`, `expires_at`).
- **Engine Handoff:** Load the rigged mesh first in Three.js / Unity / Unreal / Godot / Blender, then bind standalone skeleton clips; decode Meshopt GLB via `gltf-transform copy` / `dequantize` if needed, and save locally (MCP library is isolated from Web UI).

## Example Prompt & Expected Outcome

> **User:** *"Build a playable sci-fi knight in T-pose for my Three.js game with a Mixamo rig plus preset idle and walk animations."*
> **Expected flow:** `tripo_text_to_model` (`smart_mesh`, `Nexus-v2.0-20260801`, `quad: true`, `face_limit: 10000`, `texture: true`, `pbr: true`, `texture_quality: "standard"`) -> `tripo_rig_model` (`topology: "biped"`, `spec: "mixamo"`) -> `tripo_list_motion_presets` -> `tripo_retarget_model` (`idle`, then `walk`) -> `tripo_get_model_asset` returning rigged GLB `model_url` + both standalone clip `download_url`s (no `tripo_export_model`).

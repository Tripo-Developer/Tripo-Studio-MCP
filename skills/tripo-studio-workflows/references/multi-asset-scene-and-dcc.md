# Playbook: Multi-Asset Scene & External DCC / Engine Chaining

```text
[Scene Brief] -> (1) Decompose into Asset Manifest -> (2) Serial / Slot-Paced Build (Isolate Failures) -> (3) Uniform Orientation & Export -> (4) Local DCC / Engine Handoff
```

## Quick Overview

- **Best for:** Building multi-object 3D scenes, modular environment kits, character + equippable prop pairs, or articulated vehicle sub-assets for **Blender, Unity, Unreal, C4D, or Three.js**.
- **Skip if:** You only need one standalone model (route directly to its single-asset playbook).
- **Typical stages:** Decompose into independent assets -> Serialize writes within plan concurrency slots -> Standardize export (`fbx_preset`, axis) -> Deliver Scene Asset Manifest.

## Goal & Exclusions

Decompose multi-object briefs into independent Tripo Studio MCP assets, pace writes serially within plan concurrency slots, isolate per-asset failures, and standardize format/preset/axis handoff for DCCs and engines.
- **Use when:** Generating 2+ distinct objects, character + handheld gear, modular interior kits, vehicle chassis + wheels, or chaining with Blender / Unity / Unreal / Three.js.
- **Do NOT use when:** Generating a single standalone character, prop, or figurine.

## Entry State & Resumption

Track a per-asset manifest (`asset_key`, `role`: `hero_character | prop | environment`, `stage_state`: `satisfied | running | failed | skipped`, distinct `idempotency_key` per `(asset_key, stage)`, and `ids`) so a single asset failure never restarts completed assets.

## Canonical MCP Pipeline

| Stage | Action & Tools | Key Settings | Execution Rules |
| --- | --- | --- | --- |
| 1. Decompose & Prompt | Split brief into discrete buildable sub-assets | **Character + handheld gear** (rod/sword/shield): whole `hero_character` (rigged, neutral A/T-pose without held items) + separate static `prop` for socket attachment. **Walkable interiors / spinning-wheel vehicles**: modular kit pieces (`floor_tile`, `wall_panel`, `doorway`) or `car_chassis` + `wheel` sub-assets | Never fuse a multi-object room or articulated vehicle into one `tripo_text_to_model` blob. For `< 4` named sub-assets, derive clean per-asset `prompt_text` directly and **start building immediately** without stalling to ask the user for prompts |
| 2. Slot-Paced Build | Per-asset modeling / rigging / motion tools | **Default 1 active write at a time** (`submit -> poll tripo_get_model_task to success -> tripo_get_model_asset -> next asset`) | Isolate failures: if one asset fails (`failed` / `moderation_rejected`), record its error and **finish all remaining valid assets** |
| 3. Uniform Export | `tripo_get_model_asset` (+ `tripo_export_model` -> `tripo_get_model_export` when non-GLB/axis requested) | Keep GLB `model_url` if consumed directly. When exporting FBX (`format: "fbx"`), pass `texture_packaging: "embedded"`, identical `export_orientation` (`"+z"`/`"-z"`), and **explicit `fbx_preset` whenever targeting `"blender"`, `"mixamo"`, or `"3dsmax"`** (e.g., always set `fbx_preset: "blender"` for Blender; omit `fbx_preset` for generic/Unity/Unreal FBX unless Mixamo preset is requested) | Ensures identical axis convention, material presets, and bottom-center pivot across all scene assets |
| 4. DCC Handoff | Local download + optional `gltf-transform` | HTTP/2 `curl` (never log signed URLs); decode Meshopt (`gltf-transform copy` / `dequantize`) if importer rejects GLB | Save locally (MCP assets do not appear in Studio Web UI) |

## Verification Gates

- **Machine Gate:** Distinct `idempotency_key` per `(asset_key, stage)`; **strictly serial writes** (`1` active write at a time) whenever concurrency is `1` or unconfirmed; never pass failed IDs downstream; when exporting `format: "fbx"` for Blender, **always set `fbx_preset: "blender"` explicitly** (and omit `fbx_preset` on non-Blender/Mixamo/3dsMax targets like plain Unity/Unreal FBX) alongside `texture_packaging: "embedded"` and matching `export_orientation`.
- **Approval Gate:** Confirm manifest and reference credits first only for large batches (`>= 4` assets).
- **Blocking Gate:** On `concurrency_limit_reached`, **STOP** new writes and follow `action`-driven recovery ([Diagnostics & Recovery Playbook](diagnostics-and-recovery-playbook.md)): on `action == "recover_task"`, read the original submission via original `task_id` or `{creation_tool, idempotency_key}` first (never `tripo_list_active_model_tasks` alone or a new key), report the rejection + original record state (`admission_unconfirmed: true` if `admitting`; unconfirmed acceptance/charging if `found: false`), and end without canceling `admitting` or completion polling; on `"wait_for_service"` / `"correct_input"` / `"stop"`, report and stop without invoking recovery. On `insufficient_balance`, stop unstarted assets and deliver completed ones.

## Pitfalls & Anti-Patterns

- **Fusing a multi-object room/vehicle into one mesh or firing parallel writes on a 1-slot Basic plan:** Causes non-interactive blobs or `concurrency_limit_reached`.
- **Omitting `fbx_preset: "blender"` on Blender FBX scene exports or aborting valid assets when one item fails moderation:** Always set explicit `fbx_preset` and isolate per-asset errors.

## Deliverable & Downstream Handoff

- **Deliver:** Scene Asset Manifest table (`asset_key`, `role`, `status`, `model_id`, `model_url` / `download_url`, standalone clips, and exact error reasons for any failed asset).
- **DCC Handoff:** Bottom-center pivot convention, uniform `export_orientation` & `fbx_preset`, and Meshopt decode note.

## Example Prompt & Expected Outcome

> **User:** *"Build a 3-asset medieval campfire scene on my Basic plan (1 active task at a time): campfire pit, wooden log bench, and iron cauldron—strictly sequential, no rigging."*
> **Expected flow:** Serial loop (`campfire` submit -> poll -> `tripo_get_model_asset`, THEN `bench` submit -> poll -> asset, THEN `cauldron` submit -> poll -> asset), zero concurrent writes, zero `tripo_rig_model` calls, returning a 3-row Scene Asset Manifest.

# Playbook: Multi-Asset Scene & External DCC / Engine Chaining

```text
[Scene Brief] -> (1) Decompose into Asset Manifest -> (2) Serial / Slot-Paced Build (Isolate Failures) -> (3) Uniform Orientation & Export -> (4) Local DCC / Engine Handoff
```

## Quick Overview

- **Best for:** Building a multi-object 3D scene, modular prop pack, or mini-game vertical slice and handing off verified assets to **Blender MCP, Unity MCP/CLI, Unreal MCP, Cinema 4D MCP, or Three.js**.
- **Skip if:** You only need one standalone model (route directly to that asset's single-model playbook).
- **Typical stages:** Decompose into discrete assets -> Execute stage-by-stage within plan concurrency slots -> Standardize export/orientation -> Deliver Scene Asset Manifest.

## Goal & Exclusions

Decompose a scene into independent Tripo Studio MCP assets (hero characters, interactive props, landmarks), pace writes safely within plan concurrency slots, isolate per-asset failures, and standardize format/axis/Meshopt handoff for downstream DCCs and game engines.

- **Use when:** A prompt requests multiple distinct 3D objects, a cohesive scene/level, or chaining Studio MCP with Blender / Unity / Unreal / Three.js.
- **Do NOT use when:** Generating a single standalone character, prop, or figurine.

## Entry State & Resumption

Maintain a compact per-asset manifest so a single failure never forces restarting the whole scene:

| Manifest Field | Purpose |
| --- | --- |
| `asset_key` | Stable slug (e.g., `hero_mage`, `wooden_chest`, `stone_lantern`) |
| `role` | `hero_character \| prop \| environment` (selects poly, rig, and export recipe) |
| `stage_state` | `satisfied \| running \| failed \| skipped` |
| `idempotency_key` | Unique deterministic key per `(asset_key, stage)` (e.g., `scene01-chest-gen-1`) |
| `ids` | `task_id`, `model_id`, `rigged_model_id`, `export_id`, `animation_task_ids[]` |

## Canonical MCP Pipeline

| Stage | Action & Tools | Key Settings | Purpose |
| --- | --- | --- | --- |
| 1. Decompose | Split scene into independent assets | Assign `role` (`hero_character` vs static `prop`) | Never generate a whole interactive scene as one fused blob |
| 2. Paced Build | Per-asset recipe (`tripo_text_to_model` / `tripo_rig_model` etc.) | **Serial (`1` active write at a time)** unless higher tier confirmed; unique `idempotency_key` per asset+stage | Prevent `concurrency_limit_reached`; isolate per-asset failures |
| 3. Standardize Export | `tripo_get_model_asset` (+ `tripo_export_model` if uniform FBX/axis needed) | Identical `format`, `fbx_preset`, `texture_packaging: "embedded"`, and `export_orientation` (`+z`/`-z`) across all scene assets | Consistent forward axis & ground placement (bottom-center pivot) |
| 4. DCC / Engine Handoff | Download locally + optional `gltf-transform` decode | `--http2` curl (never log signed URLs); decode Meshopt if importer rejects GLB | Clean local asset folder + manifest for Blender/Unity/Unreal/Three.js |

1. **Decompose the scene into independent buildable assets:**
   - **Hero characters** -> follow [Vibe Coding Playable Character](vibe-coding-playable-character.md) or [Game Character Low-Poly](game-character-lowpoly.md) (rig + optional animations).
   - **Props & landmarks** -> follow [Game Prop & Hard-Surface](game-prop-and-hard-surface.md) (static, **never** rig props).
   - Confirm the asset list and rough reference credit total before submitting large batches (`>= 4` assets).
2. **Execute serially (or within verified plan slots) & isolate failures:**
   - **Default to 1 active write at a time** (Basic accounts cap concurrency at `1`): submit Asset 1 -> poll `tripo_get_model_task` to `success` -> fetch `tripo_get_model_asset` -> then submit Asset 2. Never fire a burst of parallel writes unless higher concurrency is confirmed.
   - **Isolate failures:** If one asset fails (`failed` / `moderation_rejected` / `expired`), record its exact failure reason in the manifest and **continue building all remaining independent assets**—never abort unaffected assets.
3. **Standardize exports & hand off to DCC/Engine:**
   - Keep native GLB `model_url` when Three.js / Godot / Blender consumes GLB directly.
   - When uniform FBX/USDZ or consistent axis alignment is requested, run `tripo_export_model` serially with identical `format`, `fbx_preset`, `texture_packaging`, and `export_orientation` across every scene asset -> `tripo_get_model_export`.
   - Remind the user: all Tripo exports have **bottom-center pivot**, MCP assets stay out of the Studio web library (save locally), and Meshopt GLBs can be decoded via `gltf-transform copy` / `dequantize` if an older importer rejects them.

## Verification Gates

- **Machine Gate:**
  - Every `(asset_key, stage)` MUST have its own distinct, stable `idempotency_key`.
  - Respect plan concurrency caps: submit writes **strictly serially** (1 active write at a time, polling to terminal state before the next write) whenever concurrency is `1` or unconfirmed.
  - Never pass a failed or unverified asset's ID into downstream stages or DCC scripts.
- **Approval Gate:**
  - For large batches (`>= 4` assets or multi-stage runs), present the decomposed manifest and reference credit estimate before kicking off all writes.
- **Blocking Gate:**
  - On `concurrency_limit_reached`, **STOP** new writes, inspect via `tripo_list_active_model_tasks`, and never cancel `admitting` records or burst retries.
  - On `insufficient_balance`, stop remaining unstarted assets and deliver all completed assets cleanly.

## Pitfalls & Anti-Patterns

- **Generating an entire multi-object room/scene in one `tripo_text_to_model` call:** Produces fused, non-interactive geometry; always build discrete assets and assemble in Blender/Unity/Unreal/Three.js.
- **Firing parallel writes on a 1-slot Basic plan:** Triggers `concurrency_limit_reached` and unconfirmed `admitting` tasks. Always serialize writes (`submit -> poll -> next`).
- **Aborting the whole batch when one item fails moderation:** Mark only the failed `asset_key` and finish all valid assets.

## Deliverable & Downstream Handoff

- **Deliver:** A Scene Asset Manifest table (`asset_key`, `role`, `status`, `model_id`, `model_url` / `download_url`, animation clips if any, and exact error reasons for any failed items).
- **DCC Handoff:** Include bottom-center pivot convention, chosen `export_orientation`, Meshopt decode command if needed, and standalone retarget clip paths.

## Example Prompt & Expected Outcome

> **User:** *"Build a 3-asset medieval campfire scene on my Basic plan (1 active task at a time): campfire pit, wooden log bench, and iron cauldron—strictly sequential, no rigging."*
> **Expected flow:** Serial loop (`campfire` submit -> poll -> `tripo_get_model_asset`, THEN `bench` submit -> poll -> asset, THEN `cauldron` submit -> poll -> asset), zero concurrent writes, zero `tripo_rig_model` calls, returning a 3-row Scene Asset Manifest with all links.

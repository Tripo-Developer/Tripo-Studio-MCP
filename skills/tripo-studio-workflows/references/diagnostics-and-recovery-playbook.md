# Playbook: Pipeline Diagnostics, Failure Recovery & Library Isolation

```text
[Error / Missing Link / Empty List] -> (1) Read-Only Evidence / Original-Identity Recovery -> (2) Match Diagnostic Matrix -> (3) Zero-Credit Refresh OR Clean Stop
```

## Quick Overview

- **Best for:** Diagnosing rejected MCP parameters, recovering uncertain or concurrency-rejected submissions via original identity, refreshing expired 24h download or animation links at **0 credits**, and explaining Studio MCP vs Web UI library isolation.
- **Skip if:** Starting a normal greenfield 3D asset build with no error or recovery context.
- **Typical stages:** Read-only inspection / `action`-guided recovery FIRST (`tripo_get_model_asset` / `tripo_get_model_task` / `tripo_get_model_task_by_idempotency_key` / `tripo_list_*`), then a 0-credit refresh or clean stop.

## Goal & Exclusions

Diagnose why a Tripo Studio MCP call failed, stalled, lost a link, or showed an empty library—and recover at minimum cost without blind retries or duplicate charges.
- **Use when:** Handling `invalid_arguments`, `commercial_contract_pending`, `entitlement_rejected`, `concurrency_limit_reached`, `submission_unknown`, HTTP 403 downloads, `parts_known: false`, expired retarget links, or empty `tripo_list_model_assets`.
- **Do NOT use when:** Running a fresh greenfield creation pipeline.

## Entry State & Resumption

Collect verified identifiers before acting (read-only first): `model_id` / `export_id` / `image_id`, original `task_id` OR original `{creation_tool, idempotency_key}`, and exact MCP error `code` + `action`.

## Canonical MCP Pipeline

| Observed symptom / error | Root cause | Deterministic 0-credit check / recovery |
| --- | --- | --- |
| **Expired retarget clip URL (even with ONLY `rigged_model_id` and no `task_id`) OR "no animations" in exported FBX** | **`tripo_export_model` does not bake animations** (exports mesh + skeleton ONLY); retarget animations are **standalone skeleton-only files** attached to `rigged_model_id`. | Call `tripo_get_model_asset(rigged_model_id)` directly (**0 credits**) for fresh `animations[]` links (or `tripo_get_model_task(task_id)` for `retarget_result.download_url`). **NEVER re-run `tripo_retarget_model` or `tripo_export_model`**, and explicitly explain that clips are standalone skeleton-only files not baked by export. |
| **`tripo_list_model_assets` is empty while Studio Web UI shows models** | **Expected isolation:** Studio MCP personal library is isolated from the Studio Web UI library. | Confirm once via `tripo_list_model_assets` if needed and explain MCP vs Web UI isolation (does **not** prove a wrong OAuth account). |
| **`tripo_remesh_model` rejected (`commercial_contract_pending` / invalid source)** | Accepts owned, **untextured**, **unsegmented**, **unrigged** whole models only (`500–50,000`). | Use `tripo_smart_low_poly_model` (`parts_known: true`) if segmented, or resume from the pre-texture `model_id`. |
| **`parts_known: false` on `tripo_smart_low_poly_model` or `tripo_complete_model`** | Server part catalogue is unavailable (does **not** mean unsegmented; never auto-run `tripo_segment_model`). | **Full-model `tripo_complete_model`:** omit `part_names` (unblocked). **Selected-part `tripo_complete_model` or `tripo_smart_low_poly_model`:** STOP without guessing names or expanding to all parts. |
| **`tripo_texture_model` / `tripo_rig_model` rejected** | Multiple texture refs (`image_key` + `prompt_text`), missing `texture_quality`/`delight`, segmented/already-rigged mesh, or `"humanoid"` instead of `"biped"`. | Pass **EXACTLY ONE** texture reference + explicit `texture_quality`/`delight`; rig whole unsegmented models with exact `topology` (`biped`, etc.). |
| **Fresh signed URL returns HTTP 403** | HTTP/1.1 or auth header sent to CDN. | Retry once with `curl --disable --http2 --fail` and zero MCP auth headers; refresh via `get_*` if expired. |
| **`entitlement_rejected` / `insufficient_balance` / `idempotency_conflict`** | Plan lacks feature/tier (`detailed`/`extreme`/Nexus v2/multiview; no Studio free trials via MCP), insufficient credits, or key reused with different payload. | If `action == "recover_task"`, inspect the original submission record via original identity first; report exact rejected enum/code and ask whether to switch to an entitled tier or stop (never reuse an existing key with modified parameters). |
| **`concurrency_limit_reached` / `admitting` / `submission_unknown` / `outcome_unknown`** | Active-slot cap reached or uncertain write admission/outcome. | Stop new writes immediately and execute the **`action` state table** below. |

### `concurrency_limit_reached` & Uncertain Submission Dispatch (`action` Sum-Type)

| Condition | Exact required transition |
| --- | --- |
| `action == "recover_task"` | Read original submission via original `task_id` or `tripo_get_model_task_by_idempotency_key` / `tripo_get_image_task_by_idempotency_key` (`{creation_tool, idempotency_key}`)—**never** mint a new key or substitute `tripo_list_active_model_tasks` alone. After definite rejections (`concurrency_limit_reached`, `entitlement_rejected`, `insufficient_balance`), report rejection + original record state and **end without completion polling**. After timeout/`submission_unknown`/`outcome_unknown`, poll completion **only** if recovered (`admission_unconfirmed` not set) and user authorized waiting. |
| `action` in `{"wait_for_service", "correct_input", "stop"}` | Report per `action` and **stop**; never run recovery even if incidental recovery metadata is present. |
| Recovery `found: false` OR `admission_unconfirmed: true` | `found: false`: state acceptance & charging remain unconfirmed and **stop** (**do not resubmit** with a new `idempotency_key`). `admission_unconfirmed: true` (`admitting`): state execution acceptance is unconfirmed, **never** call `tripo_cancel_model_task`, and **do not resubmit** with a new key. |
| Inspecting user `task_id` or slot occupancy | Read any supplied `task_id` via `tripo_get_model_task(task_id)`; call `tripo_list_active_model_tasks` when asked to inspect slot usage, never as a substitute for original-identity recovery. |

## Verification Gates

- **Machine Gate:** Only `action == "recover_task"` authorizes `*_by_idempotency_key`; never cancel `admission_unconfirmed: true` (`admitting`) tasks; refresh expired clips via `tripo_get_model_asset(rigged_model_id)` directly (0 credits, never ask for `task_id` first or re-run retarget/export).
- **Approval Gate:** Ask approval before replacing a failed asset with a new paid run or downgrading a rejected tier.
- **Blocking Gate:** Definite `concurrency_limit_reached` (after any `action == "recover_task"` read), `found: false`, `wait_for_service`, `admission_unconfirmed: true`, or missing original identity are hard stops without retry tutorials.

## Pitfalls & Anti-Patterns

- **Using `tripo_list_active_model_tasks` instead of `action == "recover_task"` or claiming "you were not charged" on `found: false` / `cancel`:** Active lists cannot check `admitting` records, and neither proves non-billing.
- **Re-running paid retarget/export on expired clips or treating `100%` progress in `finalizing` as `success`:** Refresh via `tripo_get_model_asset` (0 credits); confirm terminal `status == "success"` via `tripo_get_model_task`.

## Deliverable & Downstream Handoff

- **Deliver:** Root cause, verified task/asset IDs and states, any 0-credit refreshed `animations[]` / `model_url` links (always explicitly noting for retarget clips that they are **standalone skeleton-only files** and `tripo_export_model` **does not bake** animations), and clean stop or verified next step.
- **Escalation:** Direct unresolved billing/service issues to `support@tripo3d.ai` with timestamp, time zone, `task_id`, and error code (never tokens or signed URLs).

## Example Prompt & Expected Outcome

> **User:** *"My retarget animation links expired and I lost the retarget `task_id`, I only have `rigged_model_id`. Refresh the clips without spending credits."*
> **Expected flow:** Call `tripo_get_model_asset(rigged_model_id)` directly (0 credits) -> return fresh 24h `animations[]` (`animation_clip`, `download_url`, `expires_at`), explaining they are standalone skeleton-only clips (`tripo_export_model` does not bake them), with zero paid calls.

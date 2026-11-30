# Playbook: Pipeline Diagnostics, Failure Recovery & Library Isolation

```text
[Error / Missing Link / Empty List] -> (1) Read-Only Evidence Check -> (2) Match Diagnostic Matrix -> (3) Zero-Credit Refresh OR Clean Stop (No Blind Retries)
```

## Quick Overview

- **Best for:** Diagnosing rejected MCP parameters, recovering uncertain/throttled submissions, refreshing expired 24h download or animation links at **0 credits**, and explaining Studio MCP vs Web UI library isolation.
- **Skip if:** The user is simply starting a fresh 3D generation with no error or recovery context.
- **Typical stages:** Read-only inspection FIRST (`tripo_get_model_asset` / `tripo_get_model_task` / `tripo_list_*` / `tripo_get_model_task_by_idempotency_key`), then either a zero-credit refresh or a safe, verified next step.

## Goal & Exclusions

Diagnose why a Tripo Studio MCP pipeline failed, stalled, returned an error, lost a download link, or showed an empty asset list—and recover the minimum broken stage without re-running paid work or risking duplicate charges.

- **Use when:** Encountering `invalid_arguments`, `commercial_contract_pending`, `entitlement_rejected`, `concurrency_limit_reached`, `submission_unknown`, HTTP 403 downloads, `parts_known: false`, expired retarget animation URLs, or empty `tripo_list_model_assets`.
- **Do NOT use when:** Starting a normal greenfield asset creation flow.

## Entry State & Resumption

Gather verified identifiers before taking any action (read-only first):
- `model_id` / `export_id` / `image_id`
- Original `task_id`, OR original `{creation_tool, idempotency_key}` pair
- Exact MCP error `code` and `action` (`recover_task`, `correct_input`, `wait_for_service`)

## Canonical MCP Pipeline

Match the observed symptom in this deterministic table—**always prefer read-only checks and 0-credit refreshes before any paid write**:

| Observed symptom / error | Root cause & read-only check | Safe recovery action |
| --- | --- | --- |
| **Expired retarget clip URL (even with ONLY `rigged_model_id` and no `task_id`) OR "no animations" in exported FBX** | `tripo_export_model` exports mesh+rig ONLY; retarget clips are standalone files with 24h signed URLs attached to `rigged_model_id`. | Call `tripo_get_model_asset(rigged_model_id)` directly (**0 credits**) to read fresh `animations[]` links (or `tripo_get_model_task(task_id)` for `retarget_result.download_url`). **NEVER re-run `tripo_retarget_model` or `tripo_export_model`.** |
| **`tripo_list_model_assets` is empty even though Studio Web UI shows models** | **Expected isolation:** Tripo Studio MCP personal library is completely separate/isolated from the Studio Web UI library. | Call `tripo_list_model_assets` once if confirming emptiness, then clearly explain that MCP models and Web UI models are isolated (this does **not** prove a wrong OAuth account). |
| **`tripo_remesh_model` rejected (`commercial_contract_pending` / invalid source)** | `tripo_remesh_model` accepts **only** owned, **untextured**, **unsegmented** whole models (`face_limit` `500–50,000`). | If segmented, use `tripo_smart_low_poly_model` (after `parts_known: true`). If textured, resume from the pre-texture `model_id` or generate an untextured HD base. |
| **`tripo_smart_low_poly_model` or `tripo_complete_model` blocked (`parts_known: false`)** | Asset was not segmented, or `part_names` were guessed. | Check `tripo_get_model_asset` once. If `parts_known: false`, STOP—ask before running `tripo_segment_model`; never invent part names. |
| **`tripo_texture_model` rejected (`invalid_arguments`)** | Combined multiple texture inputs (e.g. `image_key` + `prompt_text`) or omitted `texture_quality`/`delight`. | Pass **EXACTLY ONE** of `image_key`, `image_id`, `images`, or `prompt_text`, plus explicit `texture_quality` and `delight`. |
| **`tripo_rig_model` rejected** | Already rigged, segmented model, or invalid `topology` (e.g., `"humanoid"` instead of `"biped"`). | Verify unrigged whole model and exact MCP `topology` (`biped`, `quadruped`, etc.). |
| **Fresh signed URL returns HTTP 403 in Python/urllib** | HTTP/1.1 or auth-header mismatch against CDN. | Retry once with HTTP/2 `curl --disable --http2 --fail` and zero MCP auth headers; if `expires_at` passed, refresh via read-only `get_*` call. |
| **`concurrency_limit_reached` or `admitting` task stuck** | Plan slot cap reached (e.g., 1 on Basic). | Call `tripo_list_active_model_tasks`. Report active/pending tasks and `admission_unconfirmed` status, then **STOP**—never cancel `admitting` records or burst retries. |
| **`submission_unknown` / timeout (`action: recover_task`)** | Uncertain write admission. | Call `tripo_get_model_task_by_idempotency_key` (or image equivalent) with exact original `{creation_tool, idempotency_key}`. If `found: false`, state acceptance & charging remain unconfirmed and **STOP** without resubmission advice. |
| **`entitlement_rejected` (`detailed`/`extreme`/Smart Mesh P2/multiview)** | Plan lacks tier/feature entitlement; MCP cannot use Studio-side free trials. | Report exact rejected enum/feature, do not promise trial access, and ask whether to switch to an entitled tier or stop. |

## Verification Gates

- **Machine Gate:**
  - Call `tripo_get_model_task_by_idempotency_key` ONLY when `action == "recover_task"`; never mint a new `idempotency_key` to "retry" an uncertain write.
  - Never call `tripo_cancel_model_task` on an unconfirmed `admitting` record (`admission_unconfirmed: true`).
  - For expired retarget animation links when the user gives `rigged_model_id`, call `tripo_get_model_asset(rigged_model_id)` directly—do NOT ask for a `task_id` first and do NOT call `tripo_retarget_model`.
- **Approval Gate:**
  - Before replacing a broken asset with a new paid generation or downgrading a quality tier after rejection, ask the user for approval.
- **Blocking Gate:**
  - `found: false` on idempotency recovery, `wait_for_service`, `admission_unconfirmed: true`, or missing original identity are hard stops—deliver verified facts cleanly without replay tutorials or speculative retry offers.

## Pitfalls & Anti-Patterns

- **Re-running paid `tripo_retarget_model` or `tripo_export_model` just to refresh expired animation links:** Read `tripo_get_model_asset(rigged_model_id).animations[]` at **0 credits**.
- **Claiming "you were not charged" after `found: false` or `tripo_cancel_model_task`:** Neither proves non-billing or a refund.
- **Treating `tripo_get_model_task_progress` `100%` as completion:** `100%` during `finalizing` is not `success`; always confirm terminal status via `tripo_get_model_task`.

## Deliverable & Downstream Handoff

- **Deliver:** Plain-language root cause, exact verified task/asset IDs and states, any zero-credit refreshed links, and the smallest verified next step (or clean stop).
- **Escalation:** For unresolved billing/service issues, direct to `support@tripo3d.ai` with timestamp, time zone, `task_id`, and error code (never include tokens or signed download URLs).

## Example Prompt & Expected Outcome

> **User:** *"My retarget animation links expired and I lost the retarget `task_id`, I only have `rigged_model_id`. Refresh the clips without spending credits."*
> **Expected flow:** Call `tripo_get_model_asset(rigged_model_id)` directly (0 credits) -> return fresh 24h `animations[]` (`animation_clip`, `download_url`, `expires_at`), zero `tripo_retarget_model` or `tripo_export_model` calls.

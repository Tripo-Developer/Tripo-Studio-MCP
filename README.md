# Tripo Studio MCP

Create 3D models from text or images with Tripo Studio in Codex, Claude Code, or Cursor. This repository packages two complementary Skills in one plugin so your agent has both exact MCP tool contracts and verified end-to-end 3D production workflows. Connect to Tripo Studio MCP and sign in to run those workflows with your Studio account.

## Included Skills

| Skill | Role | When your agent loads it |
| --- | --- | --- |
| [`tripo-studio-mcp`](skills/tripo-studio-mcp/SKILL.md) | **Tool contract & safety layer** — schemas, uploads, idempotency, credit rules, delivery, and recovery | Individual tool calls, atomic lookups, uploads, credit estimates, and safety rules |
| [`tripo-studio-workflows`](skills/tripo-studio-workflows/SKILL.md) | **Production workflow playbooks** — 8 end-to-end 3D pipelines with Machine / Approval / Blocking verification gates | Multi-stage 3D production goals, target engines, 3D printing, batch scenes, and pipeline diagnostics |

### Production Playbooks (`tripo-studio-workflows`)

- [Vibe Coding Playable Character](skills/tripo-studio-workflows/references/vibe-coding-playable-character.md) — fast low-poly Smart Mesh (`Nexus-v2.0-20260801`) textured, rigged, animated character for Three.js, Unity, Unreal, or Godot
- [Game Character Low-Poly](skills/tripo-studio-workflows/references/game-character-lowpoly.md) — Smart Mesh Nexus v2 quads (`5k–25k`), UV unwrap before texturing, PBR, and engine rig
- [Game Prop & Hard-Surface](skills/tripo-studio-workflows/references/game-prop-and-hard-surface.md) — direct Smart Mesh props OR HD -> segment -> Smart Low Poly high-to-low normal baking
- [Film & Hero High-Detail](skills/tripo-studio-workflows/references/film-hero-highdetail.md) — HD detailed base -> whole-model quad remesh -> 4K/8K textures + PBR -> Blender/DCC FBX or USDZ
- [Print-Ready Figurine](skills/tripo-studio-workflows/references/print-ready-figurine.md) — untextured HD sculpture, optional automatic part segmentation + AI part completion, `.3mf` / `.stl` export for slicer inspection
- [Retexture & Skin Variants](skills/tripo-studio-workflows/references/retexture-and-skin-variants.md) — local mesh upload/import, faithful reference-image alignment, and multi-skin PBR variants
- [Multi-Asset Scene & DCC](skills/tripo-studio-workflows/references/multi-asset-scene-and-dcc.md) — modular scene & prop decomposition, concurrency-paced serial execution, failure isolation, and Blender/Unity/Unreal handoff
- [Diagnostics & Recovery Playbook](skills/tripo-studio-workflows/references/diagnostics-and-recovery-playbook.md) — parameter & limit gates, zero-credit animation link refresh, MCP vs web library isolation, and `action`-driven concurrency / `submission_unknown` recovery

Generation and editing depend on your Studio account permissions and available credits. See the [credit rules](skills/tripo-studio-mcp/references/credit-rules.md) for reference costs.

## Quick start

1. **Install the Skills** from your project directory with Node.js 22.20 or later.

   ```sh
   npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-mcp
   npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-workflows
   ```

   Native plugin installs in **Codex**, **Claude Code**, and **Cursor Marketplace** automatically bundle both Skills together. You can also browse and install from the public registries synced with this repository:

   - **Skills.sh:** [tripo-studio-mcp](https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-mcp) and [tripo-studio-workflows](https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-workflows)
   - **ClawHub (OpenClaw):** [tripo-studio-mcp](https://clawhub.ai/tripo-ai/skills/tripo-studio-mcp) and [tripo-studio-workflows](https://clawhub.ai/tripo-ai/skills/tripo-studio-workflows) (`openclaw skills install tripo-studio-mcp` / `tripo-studio-workflows`)
   - **Cursor Marketplace:** [Tripo Studio MCP (`tripo-studio-mcp`)](https://cursor.com/marketplace) under publisher **Tripo AI (`@tripo-ai`)**, or via local plugin checkout in the [installation guide](INSTALL.md#cursor)

   To target a specific client with the Skills CLI, add `-a codex`, `-a claude-code`, or `-a cursor`. The [installation guide](INSTALL.md) also covers native plugins, manual installation, and updates.

2. **Connect to Tripo Studio MCP** in your client and authorize your account. Follow the [connection steps for your client](INSTALL.md#connect-to-tripo-studio-mcp).

3. **Verify the connection** in a new conversation with a read-only request.

   > Use the Tripo Studio MCP connection I just authorized to list up to two of my model assets and two of my recent model tasks.

   Empty lists are valid for a new account when the tool calls succeed.

## Try your first workflow

> Create a playable stylized sci-fi knight in T-pose for Three.js, auto-rig it as a Mixamo biped, attach preset idle and walk animations, and return both the rigged mesh and standalone animation clip links.

You can also attach a reference image and ask the agent to follow a specific playbook (such as mobile low-poly Smart Mesh, film quad remesh, or multi-part `.3mf` 3D printing).

## Support

- For Skill installation, documentation, or plugin discovery issues, open a [GitHub issue](https://github.com/Tripo-Developer/Tripo-Studio-MCP/issues). Include your client version, installation method, and error message. Keep tokens, signed download links, and private assets out of public issues.
- For sign-in, account, credit, or task issues, contact [Tripo support](mailto:support@tripo3d.ai). Include the task ID or error code if available.

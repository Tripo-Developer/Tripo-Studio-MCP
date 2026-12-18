<p align="center">
  <img src="./assets/readme/hero.png" width="100%" alt="Tripo Studio MCP — Production 3D generation, refinement, rigging, and export directly from AI agents">
</p>

# Tripo Studio MCP

<p>
  <a href="https://studio.tripo3d.ai/">Tripo Studio</a> ·
  <a href="https://studio.tripo3d.ai/mcp">MCP Portal</a> ·
  <a href="INSTALL.md">Install Guide</a> ·
  <a href="skills/tripo-studio-mcp/references/credit-rules.md">Credit Rules</a> ·
  <a href="https://www.tripo3d.ai/blog/tripo-studio-mcp">Blog</a> ·
  <a href="https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-mcp">Skills.sh</a>
</p>

Create, refine, texture, rig, and export 3D assets directly from **Codex**, **Claude Code**, **Antigravity**, and other MCP-compatible agents using your personal Tripo Studio account.

This repository packages the **companion Skill** and native plugin manifests for **Tripo Studio MCP** (`https://msapi.tripo3d.ai/mcp`, Streamable HTTP, OAuth 2.1 DCR — no API key or Client ID required).

## Quick start

### Option A: Let your agent set it up

Paste this prompt into an agent that can run setup commands:

> Install Tripo Studio MCP for me. Install the `tripo-studio-mcp` Skill from https://github.com/Tripo-Developer/Tripo-Studio-MCP and connect to https://msapi.tripo3d.ai/mcp using OAuth. Open the browser for sign-in, then verify the tools are available.

### Option B: Manual setup

1. **Install the Skill** (Node.js 22.20+ for the Skills CLI; add `-g` for a global user install):

   ```sh
   npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-mcp
   ```

   | Client | Native plugin install | Skills CLI target |
   | --- | --- | --- |
   | **Codex** | `codex plugin marketplace add Tripo-Developer/Tripo-Studio-MCP` -> `codex plugin add tripo-studio-mcp@tripo-studio` | `-a codex` |
   | **Claude Code** | `/plugin marketplace add Tripo-Developer/Tripo-Studio-MCP` -> `/plugin install tripo-studio-mcp@tripo-studio` | `-a claude-code` |
   | **Antigravity** | `agy plugin install https://github.com/Tripo-Developer/Tripo-Studio-MCP` ([guide](INSTALL.md#antigravity)) | `-a antigravity` |

   For **Cursor**, pass `-a cursor` to the Skills CLI or follow the [Cursor guide](INSTALL.md#cursor). For **Claude Web/Desktop**, **Kimi**, **Manus**, and other hosted or custom MCP clients (which may connect directly to MCP without local Skills), see [other MCP clients](INSTALL.md#connect-in-other-mcp-clients) and [Manus setup](INSTALL.md#connect-in-manus). Choose either the Skills CLI or the native plugin per client to avoid duplicate Skill entries.

   <details>
   <summary>Using an unversioned Skill or a release before 0.1.9?</summary>

   Skill releases prior to `0.1.9` (including unversioned installs) are deprecated, and earlier unversioned installs cannot detect newer releases automatically. Re-run the install or update command once to upgrade to `0.1.9` or later.

   </details>

2. **Connect via OAuth** to `https://msapi.tripo3d.ai/mcp` and complete Tripo sign-in in your browser. See [Connect to Tripo Studio MCP](INSTALL.md#connect-to-tripo-studio-mcp) for client-specific commands.

3. **Verify in a new session** with a read-only prompt (empty lists are valid for a new account when both calls succeed):

   > Use the Tripo Studio MCP connection I just authorized. List up to two of my model assets and two of my recent model tasks. Use read-only tools only.

   Verify the [Skill installation](INSTALL.md#verify-the-skill) separately if your client supports Skills.

## Try your first 3D asset

- **Text-to-3D with PBR textures:**
  > Create a sculpted matte-ceramic mech helmet with brass trim and weathered PBR textures, then show me the finished model preview.
- **Reference image to rigged Blender FBX:**
  > Turn this attached character concept image into a textured 3D model, auto-rig it for Blender, and export an FBX with embedded textures.
- **Optimize an existing 3D model:**
  > Reduce this textured character to a game-ready low-poly mesh, preserve its materials, and export it as an FBX for Unity.

## 3D production pipeline

<p align="center">
  <img src="./assets/readme/pipeline.svg" width="100%" alt="Tripo Studio MCP 5-stage 3D production pipeline: Generate, Refine, Materials, Animate, and Deliver">
</p>

- **Generate** — Text-to-3D, single-image, and multi-view generation (`HD` and `Smart Mesh P1`/`P2`), plus 4-view image prep, upscaling, and splitting.
- **Refine** — Remesh untextured whole models, reduce polygon counts with Smart Low-Poly, and segment or complete individual parts.
- **Materials** — Text, image, and multi-view texturing (higher resolutions subject to plan eligibility), PBR map generation, smart UV unwrapping, and texture upscaling.
- **Animate** — Auto-rigging for common DCC and game-engine skeletons (including Blender, Unity, Unreal, Mixamo, and VRM), text-to-motion, and preset retargeting.
- **Deliver** — Import (`GLB`, `GLTF`, `FBX`, `OBJ`, `STL`, `USDZ`, `3MF`, `ZIP`) and export (`GLB`, `FBX` with Blender/3ds Max/Mixamo presets, `USDZ`, `OBJ`, `STL`, `3MF`) with async task tracking and idempotent recovery (**Track & Recover**).

Tool availability and credit consumption follow your personal Tripo Studio plan. See [Credit rules](skills/tripo-studio-mcp/references/credit-rules.md) for reference estimates.

## Documentation & support

| Resource | Purpose |
| --- | --- |
| [`INSTALL.md`](INSTALL.md) | Client setup, OAuth connection, update, and uninstall steps |
| [`SKILL.md`](skills/tripo-studio-mcp/SKILL.md) | Core Skill instructions and tool routing |
| [`workflows.md`](skills/tripo-studio-mcp/references/workflows.md) · [`delivery.md`](skills/tripo-studio-mcp/references/delivery.md) | Multi-step 3D pipelines, export presets, and Blender Meshopt guidance |
| [`credit-rules.md`](skills/tripo-studio-mcp/references/credit-rules.md) | Plan gates and credit cost reference estimates |
| [Product Docs](https://www.tripo3d.ai/product-doc) · [Help Center](https://www.tripo3d.ai/help) | Tripo Studio platform documentation and FAQs |
| [GitHub Issues](https://github.com/Tripo-Developer/Tripo-Studio-MCP/issues) | Skill, plugin, or doc bugs (never post tokens, signed URLs, or private assets) |
| [Tripo Support](mailto:support@tripo3d.ai) | Sign-in, account, credit, or task ID issues |

# Tripo Studio MCP

Create, refine, rig, animate, and export 3D models with Tripo Studio directly from **Codex**, **Claude Code**, **Antigravity**, and other MCP-compatible clients.

This repository packages the **companion Skill** and native plugin manifests for **Tripo Studio MCP**. Connect the remote MCP server to access Studio tools, and install the Skill so your agent follows Tripo Studio workflows, delivery rules, and recovery best practices.

| Component | Value |
| --- | --- |
| **MCP Endpoint** | `https://msapi.tripo3d.ai/mcp` |
| **Transport** | Streamable HTTP |
| **Authentication** | OAuth 2.1 with Dynamic Client Registration (no API key or Client ID required) |
| **Skill Package** | [`skills/tripo-studio-mcp/`](skills/tripo-studio-mcp/SKILL.md) ([Skills.sh](https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-mcp)) |

## What you can do

- **Generate 3D models** from text prompts, a single reference image, or multi-view images.
- **Refine geometry and materials** with texturing, UV unwrapping, remeshing, low-poly conversion, and part segmentation.
- **Rig and animate** models using text-to-motion or preset animations.
- **Track and deliver assets** by polling tasks, fetching native previews/downloads, and importing or exporting files for game, animation, and design pipelines.

Tool availability and costs depend on your Tripo Studio account plan and credits. See [Credit rules](skills/tripo-studio-mcp/references/credit-rules.md) for reference estimates.

## Quick start

### Option A: Let your agent set it up

Paste this prompt into an agent that can run setup commands:

> Install Tripo Studio MCP for me. Install the `tripo-studio-mcp` Skill from https://github.com/Tripo-Developer/Tripo-Studio-MCP and connect to https://msapi.tripo3d.ai/mcp using OAuth. Open the browser for sign-in, then verify the tools are available.

### Option B: Manual setup

1. **Install the Skill** (Node.js 22.20+ for the Skills CLI, or use your client's native plugin):

   ```sh
   npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-mcp
   ```

   To target a specific client with the Skills CLI, pass `-a codex`, `-a claude-code`, or `-a antigravity` (add `-g` for a global user install), or use a native plugin:

   | Client | Native plugin install | Skills CLI target |
   | --- | --- | --- |
   | **Codex** | `codex plugin marketplace add Tripo-Developer/Tripo-Studio-MCP` -> `codex plugin add tripo-studio-mcp@tripo-studio` | `-a codex` |
   | **Claude Code** | `/plugin marketplace add Tripo-Developer/Tripo-Studio-MCP` -> `/plugin install tripo-studio-mcp@tripo-studio` | `-a claude-code` |
   | **Antigravity** | `agy plugin install https://github.com/Tripo-Developer/Tripo-Studio-MCP` ([guide](INSTALL.md#antigravity)) | `-a antigravity` |

   For other MCP-compatible clients, use the Skills CLI above or see the [installation guide](INSTALL.md). Choose either the Skills CLI or the native plugin per client to avoid duplicate Skill entries.

   > **Upgrading from an older version?** Skill releases prior to `0.1.9` (including unversioned installs) are deprecated, and earlier unversioned installs cannot detect newer releases automatically. Re-run the install or update command once to upgrade to `0.1.9` or later.

2. **Connect to Tripo Studio MCP** at `https://msapi.tripo3d.ai/mcp` using OAuth and complete Tripo sign-in in your browser. See [Connect to Tripo Studio MCP](INSTALL.md#connect-to-tripo-studio-mcp) for client-specific commands.

3. **Verify the connection** in a new session with a read-only prompt:

   > Use the Tripo Studio MCP connection I just authorized to list up to two of my model assets and two of my recent model tasks.

   Empty lists are valid for a new account as long as the tool calls succeed.

## Try your first model

> Create a 3D toy robot with a white body, orange joints, and blue eyes. Apply textures and show me the finished model preview.

You can also attach a reference image and ask the agent to turn it into a textured 3D model.

## Repository layout

- [`INSTALL.md`](INSTALL.md) — Detailed setup, OAuth connection, update, and uninstall steps per client.
- [`skills/tripo-studio-mcp/`](skills/tripo-studio-mcp/SKILL.md) — Core Skill entry point and task references.
- `plugin.json`, `.claude-plugin/`, `.antigravity-plugin/` — Native plugin manifests kept in version sync with releases.

## Support

- **Skill, plugin, or documentation issues:** Open a [GitHub issue](https://github.com/Tripo-Developer/Tripo-Studio-MCP/issues) with your client version, install method, and error message. Never post tokens, signed URLs, or private assets.
- **Sign-in, account, credit, or task issues:** Contact [Tripo support](mailto:support@tripo3d.ai) with the task ID or error code if available.

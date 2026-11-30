# Install the Tripo Studio MCP Skills

Codex, Claude Code, and Cursor share the same plugin package containing both Skills (`tripo-studio-mcp` for tool contracts and `tripo-studio-workflows` for verified end-to-end 3D production playbooks). To call Studio tools, also [connect Tripo Studio MCP and authorize your account](#connect-to-tripo-studio-mcp).

## Quick install with the Skills CLI

With Node.js 22.20 or later, run these from your project directory:

```sh
npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-mcp
npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-workflows
```

The CLI can detect your current agent. To target a specific client, add
`-a codex`, `-a claude-code`, or `-a cursor`. Install for the current
project, or add `-g` to install for your user account. Choose either
the Skills CLI or the native plugin for each client to avoid duplicate
Skill entries.

The Skills.sh listings ([tripo-studio-mcp](https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-mcp), [tripo-studio-workflows](https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-workflows)) and ClawHub listings ([tripo-studio-mcp](https://clawhub.ai/tripo-ai/skills/tripo-studio-mcp), [tripo-studio-workflows](https://clawhub.ai/tripo-ai/skills/tripo-studio-workflows)) point to this GitHub repository and update automatically when a new release is tagged.

Open a new session and follow [Verify the Skill](#verify-the-skill).
Use `npx skills check` to check for updates and
`npx skills update tripo-studio-mcp` (and `tripo-studio-workflows`) to apply them. Use
`npx skills remove tripo-studio-mcp` to uninstall, adding `-g` if installed globally.

The Skills CLI installs the instructions and references. Next, [connect Tripo
Studio MCP](#connect-to-tripo-studio-mcp) in your client and sign in.

## Codex

Run these commands in a terminal:

```sh
codex plugin marketplace add Tripo-Developer/Tripo-Studio-MCP
codex plugin add tripo-studio-mcp@tripo-studio
```

Open a new Codex session. To update, run `codex plugin marketplace upgrade tripo-studio`, then refresh the plugin in your client. To uninstall, run `codex plugin remove tripo-studio-mcp@tripo-studio`.

## Claude Code

Run these commands inside Claude Code:

```text
/plugin marketplace add Tripo-Developer/Tripo-Studio-MCP
/plugin install tripo-studio-mcp@tripo-studio
```

Use `/reload-plugins` or start a new session. To update, refresh the marketplace and update the plugin from `/plugin`. To uninstall, use `/plugin uninstall tripo-studio-mcp@tripo-studio`.

## Cursor

You can install **Tripo Studio MCP (`tripo-studio-mcp`)** under publisher **Tripo AI (`@tripo-ai`)** from the [Cursor Marketplace](https://cursor.com/marketplace), or clone the repository directly into Cursor's local plugin directory:

```sh
mkdir -p "$HOME/.cursor/plugins/local"
git clone https://github.com/Tripo-Developer/Tripo-Studio-MCP.git "$HOME/.cursor/plugins/local/tripo-studio-mcp"
```

Restart Cursor or run **Developer: Reload Window**, then open **Customize** and look for **Tripo Studio MCP**. To update a local checkout, pull the latest commit and reload Cursor. To uninstall, remove the plugin in Cursor or move the checkout out of the local plugin directory and reload.

## OpenClaw / ClawHub

Install the published Skills from ClawHub (`@tripo-ai`: [tripo-studio-mcp](https://clawhub.ai/tripo-ai/skills/tripo-studio-mcp) and [tripo-studio-workflows](https://clawhub.ai/tripo-ai/skills/tripo-studio-workflows)):

```sh
openclaw skills install tripo-studio-mcp
openclaw skills install tripo-studio-workflows
# or with the ClawHub CLI
npx clawhub install tripo-studio-mcp
npx clawhub install tripo-studio-workflows
```

For other compatible clients, install both [`skills/tripo-studio-mcp/`](skills/tripo-studio-mcp/) and [`skills/tripo-studio-workflows/`](skills/tripo-studio-workflows/) using the client's Skill installation instructions. Keep `SKILL.md` and `references/` together when installing or updating.

## Connect to Tripo Studio MCP

Set up the production connection for your client, then complete the Tripo sign-in in your browser. If an existing connection matches the production URL and OAuth settings below, use its existing name to sign in again.

### Connect in Codex

```sh
codex mcp add tripo --url https://msapi.tripo3d.ai/mcp --oauth-client-id studio-codex
```

Complete the browser prompt. If a matching connection is already configured or the browser does not open, run `codex mcp login tripo` using your connection name. If an existing entry uses a different URL or OAuth client ID, update that entry before signing in. Open a new Codex session after sign-in.

### Connect in Claude Code

```sh
claude mcp add --transport http --scope user --client-id studio-claude-code \
  --callback-port 3000 tripo https://msapi.tripo3d.ai/mcp
claude mcp login tripo
```

You can also open `/mcp` in Claude Code, select `tripo`, and follow the browser sign-in prompt.

### Connect in Cursor

Add the `tripo` entry to `~/.cursor/mcp.json` for all projects or to `.cursor/mcp.json` for the current project. Keep your other server entries.

```json
{
  "mcpServers": {
    "tripo": {
      "url": "https://msapi.tripo3d.ai/mcp",
      "auth": {
        "CLIENT_ID": "studio-cursor",
        "scopes": [
          "openid",
          "offline_access",
          "asset:read",
          "asset:download",
          "asset:upload",
          "asset:create",
          "asset:edit",
          "task:read",
          "task:cancel",
          "offline"
        ]
      }
    }
  }
}
```

In **Customize → MCPs**, select **Authenticate** or **Sign in** for `tripo`. After approving access in the browser, check that the connection is shown as **Connected**.

### Connect in Manus

Open **Plugins**, search for **Tripo AI**, and follow Manus's authorization prompts. This connects your Studio account through the Manus catalog.

## Verify the Skill

In a new conversation, ask: “Use the Tripo Studio MCP Skill and read its credit rules. What is the reference base cost for an HD text-to-model request?” The bundled reference should give 15 credits for the base operation before applicable add-ons. This check works without calling MCP.

## Verify the MCP connection

In a new conversation, ask the agent to use the connection you just authorized.

> Use the Tripo Studio MCP connection I just authorized. List up to two of my model assets and two of my recent model tasks. Use read-only tools only.

Use the actual tool results to confirm the connection. Empty lists are valid for a new account when both calls succeed.

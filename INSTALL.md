# Install the Tripo Studio MCP Skill

Codex, Claude Code, Cursor, and other MCP-compatible clients use the same Skill and references. To call Studio tools, also [connect Tripo Studio MCP and authorize your account](#connect-to-tripo-studio-mcp).

## Quick install with the Skills CLI

With Node.js 22.20 or later, run this from your project directory:

```sh
npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-mcp
```

The CLI can detect your current agent. To target a specific client, add
`-a codex`, `-a claude-code`, `-a cursor`, or `-a antigravity`. Install for the current
project, or add `-g` to install for your user account. Choose either
the Skills CLI or the native plugin for each client to avoid duplicate
Skill entries.

The [Skills.sh entry](https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-mcp) points to this GitHub repository and updates automatically when a new release is tagged.

> **Upgrading from an older version?** Skill releases prior to `0.1.9` (including unversioned installs) are deprecated, and earlier unversioned installs cannot detect newer releases automatically. Re-run the install or update command once to upgrade to `0.1.9` or later.

Open a new session and follow [Verify the Skill](#verify-the-skill).
Use `npx skills check` to check for updates, then run
`npx skills update tripo-studio-mcp --project` in the project root for a project install or `npx skills update tripo-studio-mcp -g` for a global user install, and open a new session. Use
`npx skills remove tripo-studio-mcp` to uninstall, adding `-g` if installed globally.

The Skills CLI installs the instructions and references. Next, [connect Tripo
Studio MCP](#connect-to-tripo-studio-mcp) in your client and sign in.

## Codex

Run these commands in a terminal:

```sh
codex plugin marketplace add Tripo-Developer/Tripo-Studio-MCP
codex plugin add tripo-studio-mcp@tripo-studio
```

Open a new Codex session. To update, run `codex plugin marketplace upgrade tripo-studio` (if `~/.codex/config.toml` pins a custom marketplace `ref`, clear or update that `ref` so it tracks `main`), then refresh the plugin in your client and open a new session. To uninstall, run `codex plugin remove tripo-studio-mcp@tripo-studio`.

## Claude Code

Run these commands inside Claude Code:

```text
/plugin marketplace add Tripo-Developer/Tripo-Studio-MCP
/plugin install tripo-studio-mcp@tripo-studio
```

Use `/reload-plugins` or start a new session. To update, refresh the `tripo-studio` marketplace and update `tripo-studio-mcp@tripo-studio` from `/plugin`, then run `/reload-plugins` (third-party GitHub marketplaces default to manual updates; you can enable **Auto-update** for `tripo-studio` under `/plugin` → Marketplaces). To uninstall, use `/plugin uninstall tripo-studio-mcp@tripo-studio`.

## Cursor

Install with `npx skills add Tripo-Developer/Tripo-Studio-MCP --skill tripo-studio-mcp -a cursor`, or clone the repository directly into Cursor's local plugin directory:

```sh
mkdir -p "$HOME/.cursor/plugins/local"
git clone https://github.com/Tripo-Developer/Tripo-Studio-MCP.git "$HOME/.cursor/plugins/local/tripo-studio-mcp"
```

Restart Cursor or run **Developer: Reload Window**, then open **Customize** and look for **Tripo Studio MCP**. To update a local checkout, pull the latest commit and reload Cursor. To uninstall, move the checkout out of the local plugin directory and reload.

## Antigravity

This repository ships a native Antigravity plugin manifest at `.antigravity-plugin/plugin.json` alongside `skills/tripo-studio-mcp/`.

With the Antigravity CLI (`agy`), install directly from GitHub:

```sh
agy plugin install https://github.com/Tripo-Developer/Tripo-Studio-MCP
```

To manage the installed plugin from the CLI, run `agy plugin list`, `agy plugin disable tripo-studio-mcp`, `agy plugin enable tripo-studio-mcp`, or `agy plugin uninstall tripo-studio-mcp`. Inside an interactive CLI session, you can also run `/plugin install <local-path>` or invoke the Skill explicitly with `/tripo-studio-mcp`.

For the Antigravity App or Antigravity IDE, you can also clone the repository directly into your global plugins directory (active across all workspaces) or into `.agents/plugins/tripo-studio-mcp` at a project root (workspace-scoped):

```sh
mkdir -p "$HOME/.gemini/config/plugins"
git clone https://github.com/Tripo-Developer/Tripo-Studio-MCP.git "$HOME/.gemini/config/plugins/tripo-studio-mcp"
```

Open **Customizations → Installed** in the Antigravity App (or the **Customizations** dropdown in the Antigravity IDE) to confirm **Tripo Studio** is listed with the `tripo-studio-mcp` Skill and starter prompts. To update a local checkout, pull the latest commit. To uninstall, use **Customizations → Installed** or remove the cloned folder.

## Other compatible clients

For other compatible clients, install the entire [`skills/tripo-studio-mcp/`](skills/tripo-studio-mcp/) folder using the client's Skill installation instructions. Keep `SKILL.md` and `references/` together when installing or updating.

## Connect to Tripo Studio MCP

Tripo Studio MCP (`https://msapi.tripo3d.ai/mcp`) connects over Streamable HTTP using **OAuth with Dynamic Client Registration (DCR)** — no API key, Client ID, or fixed callback port is required.

Set up the connection for your client, then complete the Tripo sign-in in your browser. If you previously configured a static client ID (such as `studio-codex`, `studio-claude-code`, or `studio-cursor`), remove that entry and reconnect using the simplified steps below.

### Connect in Codex

```sh
codex mcp add tripo --url https://msapi.tripo3d.ai/mcp
```

Complete the browser prompt. If a matching connection is already configured or the browser does not open, run `codex mcp login tripo` using your connection name. If an older `tripo` entry used `--oauth-client-id studio-codex` or a custom callback URL, remove it first with `codex mcp remove tripo` before re-adding. Open a new Codex session after sign-in.

### Connect in Claude Code

```sh
claude mcp add --transport http --scope user tripo https://msapi.tripo3d.ai/mcp
claude mcp login tripo
```

You can also open `/mcp` in Claude Code, select `tripo`, and follow the browser sign-in prompt. If an older `tripo` entry specified `--client-id studio-claude-code` or `--callback-port`, remove it first (`claude mcp remove tripo`) and re-add without those flags.

### Connect in Cursor

Add the `tripo` entry to `~/.cursor/mcp.json` for all projects or to `.cursor/mcp.json` for the current project. Keep your other server entries.

```json
{
  "mcpServers": {
    "tripo": {
      "url": "https://msapi.tripo3d.ai/mcp"
    }
  }
}
```

In **Customize → MCPs**, select **Authenticate** or **Sign in** for `tripo`. After approving access in the browser, check that the connection is shown as **Connected**.

### Connect in Antigravity

Add the `tripo` server entry to `~/.gemini/config/mcp_config.json` (global, all projects) or `.agents/mcp_config.json` (current workspace). Keep your other server entries.

```json
{
  "mcpServers": {
    "tripo": {
      "serverUrl": "https://msapi.tripo3d.ai/mcp"
    }
  }
}
```

Then complete browser sign-in for your Antigravity surface:

- **Antigravity App:** Open **Customizations → Installed**, scroll to **MCP Servers**, click **Authenticate** next to `tripo`, finish browser sign-in, and submit the authorization code when prompted.
- **Antigravity CLI:** Run `/mcp` inside a session to inspect `tripo` and complete authentication.
- **Antigravity IDE:** Open **… → MCP Servers → Manage MCP Servers → View raw config** to edit `mcp_config.json`, then authenticate `tripo`.

### Connect in other MCP clients

Any MCP client that supports Streamable HTTP and OAuth Dynamic Client Registration (including Claude Web / Desktop Custom Connectors and Kimi hosted MCP clients) can connect directly to `https://msapi.tripo3d.ai/mcp` with OAuth enabled and no Client ID.

- **Claude Web / Desktop Custom Connectors:** Add `https://msapi.tripo3d.ai/mcp` as a custom connector, leave the OAuth Client ID field empty, and complete the browser sign-in flow.
- **Kimi hosted MCP clients:**
  ```json
  {
    "url": "https://msapi.tripo3d.ai/mcp",
    "auth": "oauth"
  }
  ```

### Connect in Manus

Open **Plugins**, search for **Tripo AI**, and follow Manus's authorization prompts. This connects your Studio account through the Manus catalog.

## Verify the Skill

In a new conversation, ask: “Use the Tripo Studio MCP Skill and read its credit rules. What is the reference base cost for an HD text-to-model request?” The answer should match the HD rows in [Credit rules](skills/tripo-studio-mcp/references/credit-rules.md) for the base operation before applicable add-ons. This check works without calling MCP.

## Verify the MCP connection

In a new conversation, ask the agent to use the connection you just authorized.

> Use the Tripo Studio MCP connection I just authorized. List up to two of my model assets and two of my recent model tasks. Use read-only tools only.

Use the actual tool results to confirm the connection. Empty lists are valid for a new account when both calls succeed.

"""Check the public Skill package without network access or dependencies."""

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

NAME = "tripo-studio-mcp"
WORKFLOW_SKILL_NAME = "tripo-studio-workflows"
SKILLS = (NAME, WORKFLOW_SKILL_NAME)
MAX_WORKFLOW_ENTRY_LINES = 180
MARKETPLACES = (
    ".agents/plugins/marketplace.json",
    ".claude-plugin/marketplace.json",
    ".cursor-plugin/marketplace.json",
)
PUBLIC_HOSTS = {"studio.tripo3d.ai", "www.tripo3d.ai", "gltf-transform.dev",
                "agent-plugins.org", "github.com"}
PUBLIC_EXACT_URLS = {
    "https://msapi.tripo3d.ai/mcp",
    "https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-mcp",
    "https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-workflows",
    "https://clawhub.ai/tripo-ai/skills/tripo-studio-mcp",
    "https://clawhub.ai/tripo-ai/skills/tripo-studio-workflows",
    "https://cursor.com/marketplace",
}
INTERNAL = re.compile(
    r"feishu\.cn|larksuite\.com|devops\.tripo3d\.ai|vast-internal\.com|"
    r"\b(?:env-forrest-mcp|env-creation|env-base)\b|\.svc\.cluster\.local|"
    r"github\.com[:/]vast-enterprise(?:/|\b)|BEGIN [A-Z ]*PRIVATE KEY",
    re.IGNORECASE,
)
WORKFLOW_FORBIDDEN_TOKENS = (
    "element_extraction",
    "detect_parts",
    "decompose_image",
    "generate_hd_model_image",
    "generate_hd_model_multiview",
    "generate_smart_mesh_image",
    "generate_smart_mesh_multiview",
    "split_model",
    "AI 3D Lab",
    "execution-plan.v4",
    "rig_type: humanoid",
    'rig_type: "humanoid"',
    "topology: humanoid",
)
WORKFLOW_REQUIRED_HEADINGS = (
    "## Goal & Exclusions",
    "## Entry State & Resumption",
    "## Canonical MCP Pipeline",
    "## Verification Gates",
    "## Pitfalls & Anti-Patterns",
    "## Deliverable & Downstream Handoff",
)
WORKFLOW_REQUIRED_GATES = ("Machine Gate", "Approval Gate", "Blocking Gate")
LINK = re.compile(r"\]\(<?([^\s)>]+)>?(?:\s+[\"'][^)]*[\"'])?\)")
URL = re.compile(r"(?:https?://|(?<!:)//)[^\s<>\"'`\)\]]+", re.IGNORECASE)


def validate(root):
    errors = []

    def problem(path, message):
        errors.append(f"{path}: {message}")

    def manifest(path):
        try:
            value = json.loads((root / path).read_text())
            if isinstance(value, dict):
                return value
        except (OSError, ValueError):
            pass
        problem(path, "expected a readable JSON object")
        return {}

    expected_cursor_skills = [f"./skills/{skill_name}" for skill_name in SKILLS]
    versions = set()
    for path in ("plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json"):
        data = manifest(path)
        if data.get("name") != NAME or not isinstance(data.get("description"), str) or not data["description"].strip():
            problem(path, "expected the shared plugin name and a description")
        version = data.get("version")
        if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
            problem(path, "expected a release version such as 0.1.0")
        else:
            versions.add(version)
        if path.startswith(".cursor-plugin"):
            if data.get("skills") != expected_cursor_skills:
                problem(path, f"expected skills to equal {expected_cursor_skills}")
            logo = data.get("logo")
            if not isinstance(logo, str) or not (root / logo).is_file():
                problem(path, "expected a valid relative logo file path")
        if any(key in data for key in ("mcp", "mcpServers", "apps")):
            problem(path, "keep MCP connection configuration outside the public package")
    if len(versions) > 1:
        problem("plugin manifests", "versions differ")

    for path in MARKETPLACES:
        data = manifest(path)
        source = {"source": "local", "path": "./"} if path.startswith(".agents/") else "./"
        entries = data.get("plugins")
        if (data.get("name") != "tripo-studio" or not isinstance(entries, list)
                or len(entries) != 1 or not isinstance(entries[0], dict)
                or entries[0].get("name") != NAME or entries[0].get("source") != source):
            problem(path, "expected one marketplace entry pointing to the root plugin")
        elif path.startswith(".cursor-plugin"):
            entry_version = entries[0].get("version")
            if not isinstance(entry_version, str) or entry_version not in versions:
                problem(path, "expected Cursor marketplace plugin entry version to match plugin.json")

    skill_roots = {}
    for skill_name in SKILLS:
        skill_root = root / "skills" / skill_name
        skill_roots[skill_name] = skill_root
        entry = skill_root / "SKILL.md"
        try:
            text = entry.read_text()
            frontmatter = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
            if (not frontmatter or not re.search(rf"^name: {re.escape(skill_name)}$", frontmatter[1], re.MULTILINE)
                    or not re.search(r"^description: +\S", frontmatter[1], re.MULTILINE)):
                problem(entry.relative_to(root), "expected Skill name and description in frontmatter")
            if skill_name == WORKFLOW_SKILL_NAME and len(text.splitlines()) > MAX_WORKFLOW_ENTRY_LINES:
                problem(
                    entry.relative_to(root),
                    f"exceeds progressive-disclosure line limit of {MAX_WORKFLOW_ENTRY_LINES}",
                )
        except OSError:
            problem(entry.relative_to(root), "missing Skill entry point")

    for name in ("mcp.json", ".mcp.json", ".app.json"):
        if (root / name).exists():
            problem(name, "keep MCP connection configuration outside the public package")

    paths = [root / name for name in ("README.md", "INSTALL.md", "plugin.json", *MARKETPLACES,
             ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json")]
    for skill_root in skill_roots.values():
        paths.extend(p for p in skill_root.rglob("*") if p.is_file() or p.is_symlink())

    workflow_root = skill_roots[WORKFLOW_SKILL_NAME]
    workflow_entry = workflow_root / "SKILL.md"
    workflow_linked_refs = set()

    for path in paths:
        relative = path.relative_to(root)
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            problem(relative, "package files must stay inside the repository")
            continue
        try:
            text = path.read_text()
        except (OSError, UnicodeError):
            problem(relative, "expected a readable text file")
            continue
        if INTERNAL.search(unquote(text)):
            problem(relative, "contains an internal link or test environment identifier")
        if path.is_relative_to(workflow_root):
            for forbidden in WORKFLOW_FORBIDDEN_TOKENS:
                if forbidden in text:
                    problem(relative, f"references unsupported or non-MCP token {forbidden!r}")
            if path.parent == workflow_root / "references":
                for heading in WORKFLOW_REQUIRED_HEADINGS:
                    if heading not in text:
                        problem(relative, f"missing required playbook section {heading!r}")
                for marker in WORKFLOW_REQUIRED_GATES:
                    if marker not in text:
                        problem(relative, f"missing required gate marker {marker!r}")
        for raw in URL.findall(text):
            try:
                url = urlsplit(raw)
                github_repo = url.path.lower().split("/")[1:3]
                allowed = raw in PUBLIC_EXACT_URLS or (url.scheme == "https" and url.hostname in PUBLIC_HOSTS
                           and not (url.username or url.password or url.port)
                           and (url.hostname != "github.com" or github_repo in (
                               ["tripo-developer", "tripo-studio-mcp"],
                               ["tripo-developer", "tripo-studio-mcp.git"],
                           )))
            except ValueError:
                allowed = False
            if not allowed:
                problem(relative, f"uses a URL outside the approved public destinations ({raw})")
        if path.suffix != ".md":
            continue
        boundary = root
        for skill_root in skill_roots.values():
            if path.is_relative_to(skill_root):
                boundary = skill_root
                break
        for raw in LINK.findall(text):
            url = urlsplit(raw)
            if url.scheme or url.netloc:
                if url.scheme not in ("https", "mailto"):
                    problem(relative, "unsupported link scheme")
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if not target.is_relative_to(boundary) or not target.exists():
                problem(relative, f"missing or out-of-package reference {raw}")
            else:
                if path == workflow_entry and target != workflow_entry:
                    workflow_linked_refs.add(target)
                if url.fragment and target.is_file() and target.suffix == ".md":
                    headings = re.findall(r"^#{1,6}\s+(.+)$", target.read_text(), re.MULTILINE)
                    anchors = {re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
                               for heading in headings}
                    if unquote(url.fragment) not in anchors:
                        problem(relative, f"missing heading reference {raw}")

    wf_refs_dir = workflow_root / "references"
    if wf_refs_dir.is_dir():
        for ref_file in sorted(wf_refs_dir.glob("*.md")):
            if ref_file.resolve() not in workflow_linked_refs:
                problem(ref_file.relative_to(root), "orphaned workflow playbook not linked directly from SKILL.md")
    else:
        problem(wf_refs_dir.relative_to(root), "missing workflow playbooks directory")

    return errors


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]).resolve()
    errors = validate(root)
    if errors:
        sys.exit("\n".join(errors))
    print("Public Skill package checks passed")

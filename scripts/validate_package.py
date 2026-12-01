"""Check the public Skill package with YAML frontmatter parsing (PyYAML when available, stdlib fallback otherwise)."""

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    import yaml as _pyyaml
except ImportError:  # pragma: no cover - dependency-free fallback
    _pyyaml = None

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
WORKFLOW_SEMANTIC_FORBIDDEN = (
    (
        re.compile(r"geometry_quality[^\n]*and[^\n]*generate_parts[^\n]*are\s+HD-only\s*\(v3\.1", re.IGNORECASE),
        "geometry_quality is exclusive to HD v3.1-20260211 (not v3.0/v2.5)",
    ),
    (
        re.compile(r"ALWAYS\s+pass\s+explicit\s+`fbx_preset`|never\s+leave\s+`fbx_preset`\s+omitted", re.IGNORECASE),
        "fbx_preset is optional and applies only when targeting blender/3dsmax/mixamo",
    ),
    (
        re.compile(r"must\s+(?:always\s+)?run\s+`tripo_uv_unwrap`\s+before\s+`tripo_rig_model`", re.IGNORECASE),
        "missing standalone UV/texture/PBR must not universally block tripo_rig_model",
    ),
    (
        re.compile(r"full[- ]model\s+`tripo_complete_model`\s+requires\s+`parts_known:\s*true`", re.IGNORECASE),
        "full-model tripo_complete_model omits part_names and is not blocked by parts_known=false",
    ),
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

KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s+(.*)|\s*)$")
BLOCK_HEADER_RE = re.compile(r"^([>|])(?:([1-9])([+-])?|([+-])([1-9])?)?(?:\s+#.*)?$")
YAML_NON_STR = {
    "null", "Null", "NULL", "~", "true", "True", "TRUE", "false", "False", "FALSE",
    "yes", "Yes", "YES", "no", "No", "NO", "on", "On", "ON", "off", "Off", "OFF",
    ".inf", ".Inf", ".INF", "+.inf", "-.inf", ".nan", ".NaN", ".NAN",
}
YAML_NUM_DATE_RE = re.compile(
    r"^(?:[-+]?(?:0|[1-9][0-9_]*)|0x[0-9a-fA-F_]+|0o?[0-7_]+|"
    r"[-+]?(?:[0-9][0-9_]*\.[0-9_]*(?:[eE][-+]?[0-9]+)?|\.[0-9_]+(?:[eE][-+]?[0-9]+)?|[0-9][0-9_]*[eE][-+]?[0-9]+)|"
    r"\d{4}-\d{2}-\d{2}(?:[Tt ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?)$"
)
YAML_PLAIN_BAD_START = ("- ", "-\t", "? ", "?\t", ",", "[", "{", "*", "&", "!", "|", ">", "%", "@", "`")


def _fold_yaml_lines(lines_list):
    out, para, blanks = [], [], 0
    for item in lines_list:
        if item == "":
            if para:
                out.append(" ".join(para))
                para = []
            blanks += 1
        else:
            if blanks > 0:
                if out:
                    out[-1] = out[-1] + ("\n" * blanks)
                else:
                    out.append("\n" * (blanks - 1))
                blanks = 0
            para.append(item)
    if para:
        if out and out[-1].endswith("\n"):
            out[-1] = out[-1] + " ".join(para)
        else:
            out.append(" ".join(para))
    elif blanks > 0 and out:
        out[-1] = out[-1] + ("\n" * blanks)
    return "\n".join(out)


def _parse_frontmatter_yaml(entry_text):
    normalized = entry_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    m = re.match(r"\A---[ \t]*\n(.*?\n)---[ \t]*(?:\n|\Z)", normalized, re.DOTALL)
    if not m:
        raise ValueError("missing or malformed YAML frontmatter delimiters ('---')")
    raw = m.group(1)
    if _pyyaml is not None:
        data = _pyyaml.safe_load(raw)
        if not isinstance(data, dict):
            raise ValueError("frontmatter root must be a YAML mapping")
        return data

    lines = raw.splitlines()
    mapping = {}
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if "\t" in line:
            raise ValueError(f"line {i + 1}: tab characters are invalid YAML indentation")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if line[0].isspace() or line.startswith("- ") or line == "-":
            raise ValueError(f"line {i + 1}: invalid top-level YAML mapping entry")
        km = KEY_RE.match(line)
        if not km:
            raise ValueError(f"line {i + 1}: expected 'key: value'")
        key = km.group(1)
        if key in mapping:
            raise ValueError(f"line {i + 1}: duplicate key {key!r}")
        rest = (km.group(2) or "").strip()

        bm = BLOCK_HEADER_RE.match(rest) if rest and rest[0] in (">", "|") else None
        if bm:
            folded = bm.group(1) == ">"
            exp_ind = bm.group(2) or bm.group(5)
            indent = int(exp_ind) if exp_ind else None
            chomp = bm.group(3) or bm.group(4) or ""
            i += 1
            block_lines = []
            while i < n:
                bline = lines[i]
                if "\t" in bline:
                    raise ValueError(f"line {i + 1}: tab characters are invalid YAML indentation")
                if bline.strip() == "":
                    block_lines.append((0, ""))
                    i += 1
                    continue
                cur_ind = len(bline) - len(bline.lstrip(" "))
                if cur_ind == 0:
                    break
                if indent is None:
                    indent = cur_ind
                elif cur_ind < indent:
                    raise ValueError(f"line {i + 1}: inconsistent block scalar indentation")
                block_lines.append((cur_ind, bline[indent:]))
                i += 1
            if indent is None or all(txt == "" for _, txt in block_lines):
                mapping[key] = ""
                continue
            trailing_blanks = 0
            while block_lines and block_lines[-1][1] == "":
                block_lines.pop()
                trailing_blanks += 1
            if folded:
                segs_out, batch = [], []
                for cur_ind, txt in block_lines:
                    if txt != "" and cur_ind > indent:
                        if batch:
                            segs_out.append(_fold_yaml_lines(batch))
                            batch = []
                        segs_out.append(txt)
                    else:
                        batch.append(txt)
                if batch:
                    segs_out.append(_fold_yaml_lines(batch))
                val = "\n".join(segs_out)
            else:
                val = "\n".join(txt for _, txt in block_lines)
            if chomp == "+":
                val = val + "\n" + ("\n" * trailing_blanks)
            elif chomp != "-":
                val = val + "\n"
            mapping[key] = val
            continue

        if rest == "" or rest.startswith("#"):
            mapping[key] = None
            i += 1
            continue

        if rest.startswith(('"', "'")):
            quote = rest[0]
            if not rest.endswith(quote) or len(rest) < 2:
                raise ValueError(f"line {i + 1}: unsupported or unterminated quoted scalar in fallback")
            inner = rest[1:-1]
            mapping[key] = inner.replace("''", "'") if quote == "'" else bytes(inner, "utf-8").decode("unicode_escape")
            i += 1
            continue

        def _check_plain(seg, ln):
            if " #" in seg or "\t#" in seg:
                seg = re.split(r"[ \t]#", seg, maxsplit=1)[0].rstrip()
            if seg in ("", "-", "?") or seg.startswith("#") or seg.startswith(YAML_PLAIN_BAD_START):
                raise ValueError(f"line {ln}: invalid plain YAML scalar")
            if re.search(r":(?:\s|$)", seg):
                raise ValueError(f"line {ln}: unquoted ': ' in plain YAML scalar")
            return seg

        segs = [_check_plain(rest, i + 1)]
        i += 1
        while i < n and (lines[i].strip() == "" or lines[i].startswith(" ")):
            if lines[i].strip() == "":
                if i + 1 < n and lines[i + 1].startswith(" "):
                    segs.append("")
                    i += 1
                    continue
                break
            segs.append(_check_plain(lines[i].strip(), i + 1))
            i += 1
        plain_val = _fold_yaml_lines(segs)
        mapping[key] = None if (plain_val in YAML_NON_STR or YAML_NUM_DATE_RE.match(plain_val)) else plain_val

    if not mapping:
        raise ValueError("frontmatter mapping is empty")
    return mapping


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
            text = entry.read_text(encoding="utf-8")
            try:
                fm = _parse_frontmatter_yaml(text)
            except Exception as exc:
                problem(entry.relative_to(root), f"invalid YAML frontmatter ({exc})")
                fm = {}
            if fm:
                if fm.get("name") != skill_name:
                    problem(entry.relative_to(root), f"expected frontmatter name {skill_name!r}, got {fm.get('name')!r}")
                desc = fm.get("description")
                if not isinstance(desc, str) or not desc.strip():
                    problem(entry.relative_to(root), "expected non-empty string description in frontmatter")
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
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            problem(relative, "expected a readable text file")
            continue
        if INTERNAL.search(unquote(text)):
            problem(relative, "contains an internal link or test environment identifier")
        if path.is_relative_to(workflow_root):
            for forbidden in WORKFLOW_FORBIDDEN_TOKENS:
                if forbidden in text:
                    problem(relative, f"references unsupported or non-MCP token {forbidden!r}")
            for sem_re, sem_msg in WORKFLOW_SEMANTIC_FORBIDDEN:
                if sem_re.search(text):
                    problem(relative, sem_msg)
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
                    headings = re.findall(r"^#{1,6}\s+(.+)$", target.read_text(encoding="utf-8"), re.MULTILINE)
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

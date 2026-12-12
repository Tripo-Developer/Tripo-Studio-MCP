"""Build and verify a reproducible Tripo Studio upload for the OpenAI directory."""

import argparse
import json
import posixpath
import re
import tempfile
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "tripo-studio-mcp"
SKILL = Path("skills") / NAME
AGENT = f"{SKILL.as_posix()}/agents/openai.yaml"
ENDPOINT = "https://msapi.tripo3d.ai/mcp"
SCOPES = {"asset:read", "asset:download", "asset:upload", "asset:create",
          "asset:edit", "task:read", "task:cancel"}
TEMPLATES = {
    "plugin.json": "openai-plugin/plugin.json",
    "mcp.json": "openai-plugin/mcp.json",
    "assets/logo.png": "assets/logo.png",
    AGENT: "openai-plugin/agents/openai.yaml",
}
REQUIRED = set(TEMPLATES) | {
    f"{SKILL.as_posix()}/{path}" for path in (
        "SKILL.md", "references/workflows.md", "references/delivery.md", "references/credit-rules.md"
    )
}
MAX_BYTES = 100_000_000
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
PUBLIC_HOSTS = {"studio.tripo3d.ai", "www.tripo3d.ai", "gltf-transform.dev",
                "agent-plugins.org", "antigravity.google", "github.com"}
PUBLIC_EXACT_URLS = {
    ENDPOINT,
    "https://www.skills.sh/tripo-developer/tripo-studio-mcp/tripo-studio-mcp",
    "https://cursor.com/marketplace",
}
URL = re.compile(r"(?:https?://|(?<!:)//)[^\s<>\"'`\)\]]+", re.IGNORECASE)
INTERNAL = re.compile(
    r"feishu\.cn|larksuite\.com|devops\.tripo3d\.ai|vast-internal\.com|"
    r"\b(?:env-forrest-mcp|env-creation|env-base)\b|\.svc\.cluster\.local|"
    r"github\.com[:/]vast-enterprise(?:/|\b)",
    re.IGNORECASE,
)
CJK = re.compile(
    r"[\u1100-\u11ff\u2e80-\u33ff\u3400-\u4dbf\u4e00-\u9fff"
    r"\uac00-\ud7af\uf900-\ufaff\ufe30-\ufe4f\uff00-\uffef\U00020000-\U000323af]"
)
LINK = re.compile(
    r"(?:\]\(\s*|^ {0,3}\[[^\]]+\]:[ \t]*)"
    r"(?:<([^>\n]+)>|([^\s()<>]+(?:\([^()\n]*\)[^\s()<>]*)*))",
    re.MULTILINE,
)


def public_text_errors(text):
    decoded = unquote(text)
    if INTERNAL.search(decoded):
        yield "contains an internal link or test environment identifier"
    if CJK.search(decoded):
        yield "contains non-English CJK characters; keep public package text and examples in English"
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
            yield "uses a URL outside the approved public destinations"


def markdown_anchors(text):
    headings = re.findall(r"^#{1,6}\s+(.+)$", text, re.MULTILINE)
    return {re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-") for heading in headings}


def markdown_links(text):
    """Yield inline destinations and reference definitions, including image links."""
    for angle, plain in LINK.findall(text):
        yield angle or plain


def validate_templates(plugin, mcp, agent):
    # The directory plugin and the bundled Skill have independent release versions.
    try:
        extension = plugin["extensions"]["com.openai"]
        version = plugin["version"]
        notes = extension["publication"]["release_notes"]
        if (plugin["name"] != "tripo-studio" or not SEMVER.fullmatch(version)
                or not isinstance(notes, str) or NAME not in notes
                or any(extension["interface"][key] != "./assets/logo.png" for key in ("logo", "composerIcon"))):
            raise ValueError("invalid plugin metadata")
        server = mcp["mcpServers"]["tripo-studio"]
        auth = server["extensions"]["com.openai"]["auth"]
        if (server["type"] != "streamable-http" or server["url"] != ENDPOINT
                or auth["type"] != "oauth" or auth["client"]["mode"] != "provided"
                or auth["client"]["clientId"] != "studio-chatgpt"
                or auth["client"]["tokenEndpointAuthMethod"] != "none"
                or not isinstance(auth["baseScopes"], list) or set(auth["baseScopes"]) != SCOPES):
            raise ValueError("invalid MCP connection or OAuth scopes")
    except (KeyError, TypeError) as exc:
        raise ValueError(f"invalid OpenAI manifest field: {exc}") from exc

    # Accept the template's small, fixed YAML layout with JSON-quoted scalars.
    layout = (
        "interface:", "  display_name:", "  short_description:", "  default_prompt:",
        "dependencies:", "  tools:", "    - type:", "      value:", "      description:",
        "      transport:", "      url:",
    )
    lines = agent.splitlines()
    if len(lines) != len(layout):
        raise ValueError(f"{AGENT}: unexpected template structure")
    fields = {}
    for prefix, line in zip(layout, lines):
        key = prefix.strip(" -:")
        if key in ("interface", "dependencies", "tools"):
            if line != prefix:
                raise ValueError(f"{AGENT}: expected {prefix}")
            continue
        if not line.startswith(prefix + ' "'):
            raise ValueError(f"{AGENT}: expected {prefix}")
        value = json.loads(line[len(prefix):])
        if not value.strip() or CJK.search(value) or INTERNAL.search(value):
            raise ValueError(f"{AGENT}: invalid {key}")
        fields[key] = value
    if (f"${NAME}" not in fields["default_prompt"] or fields["type"] != "mcp"
            or fields["value"] != "tripo-studio" or fields["transport"] != "streamable_http"
            or fields["url"] != ENDPOINT):
        raise ValueError(f"{AGENT}: incorrect skill prompt or MCP dependency")
    return version


def validate_links(name, text, archive, names):
    for raw in markdown_links(text):
        url = urlsplit(raw)
        if url.scheme or url.netloc:
            if url.scheme not in ("https", "mailto"):
                raise ValueError(f"{name}: unsupported link scheme in {raw}")
            continue
        target = name
        if url.path:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(url.path)))
        if target not in names or not target.startswith(SKILL.as_posix() + "/"):
            raise ValueError(f"{name}: missing or out-of-package reference {raw}")
        if url.fragment and target.endswith(".md"):
            if unquote(url.fragment) not in markdown_anchors(archive.read(target).decode("utf-8")):
                raise ValueError(f"{name}: missing heading reference {raw}")


def validate_zip(path):
    if path.stat().st_size >= MAX_BYTES:
        raise ValueError("ZIP must be smaller than 100 MB")
    with ZipFile(path) as archive:
        names = set(archive.namelist())
        if len(names) != len(archive.infolist()):
            raise ValueError("duplicate ZIP entry")
        if missing := REQUIRED - names:
            raise ValueError(f"missing ZIP entries: {sorted(missing)}")
        manifests = {}
        agent = ""
        for name in sorted(names):
            if (PureWindowsPath(name).anchor or "\\" in name
                    or any(part in ("", ".", "..", ".DS_Store") for part in name.split("/"))
                    or (name not in TEMPLATES and not name.startswith(SKILL.as_posix() + "/"))):
                raise ValueError(f"invalid ZIP path: {name}")
            data = archive.read(name)
            if name == "assets/logo.png":
                continue
            text = data.decode("utf-8")
            if name.endswith(".json"):
                try:
                    manifests[name] = json.loads(text)
                    text = json.dumps(manifests[name], ensure_ascii=False, allow_nan=False)
                except ValueError as exc:
                    raise ValueError(f"{name}: invalid JSON: {exc}") from exc
            elif name == AGENT:
                agent = text
            for error in public_text_errors(name + "\n" + text):
                raise ValueError(f"{name}: {error}")
            if name.endswith(".md"):
                validate_links(name, text, archive, names)
        return validate_templates(manifests["plugin.json"], manifests["mcp.json"], agent)


def build(root, output=None, *, check_only=False):
    sources = {name: root / src for name, src in TEMPLATES.items()}
    for path in (root / SKILL).rglob("*"):
        relative = path.relative_to(root)
        if any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
            continue
        if path.is_symlink() or relative.as_posix() in sources:
            raise ValueError(f"unexpected Skill entry: {relative}")
        if path.is_file():
            sources[relative.as_posix()] = path

    # Validate before replacing an existing artifact. Keep the rename on one filesystem.
    directory = None if check_only else (output.parent if output else root / "dist")
    if directory:
        directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        path = Path(tmp) / "upload.zip"
        with ZipFile(path, "w") as archive:
            for name, source in sorted(sources.items()):
                if source.is_symlink() or not source.resolve().is_relative_to(root):
                    raise ValueError(f"invalid package source: {source}")
                info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
        version = validate_zip(path)
        if not check_only:
            return path.replace(output or directory / f"tripo-studio-{version}.zip")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="destination ZIP (default: dist/tripo-studio-<version>.zip)")
    parser.add_argument("--check-only", action="store_true", help="validate in a temporary directory only")
    args = parser.parse_args()
    try:
        path = build(ROOT, args.output, check_only=args.check_only)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"OpenAI ZIP validation failed: {exc}\n")
    if path:
        print(f"Built and validated {path} ({path.stat().st_size} bytes)")
    else:
        print("OpenAI ZIP checks passed")


if __name__ == "__main__":
    main()

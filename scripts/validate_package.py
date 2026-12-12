"""Check the public Skill package without network access or dependencies."""

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

if __package__:
    from . import build_openai_zip as openai_zip
else:
    import build_openai_zip as openai_zip

NAME = openai_zip.NAME
SKILL = openai_zip.SKILL
SEMVER = openai_zip.SEMVER
BODY_RELEASE = re.compile(r"^Skill release:[ \t]*(\S+)[ \t]*$", re.MULTILINE)
KEY_LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]+(.*)|[ \t]*)$")
YAML_NON_STR_WORDS = {
    "null", "Null", "NULL", "~",
    "true", "True", "TRUE", "false", "False", "FALSE",
    "yes", "Yes", "YES", "no", "No", "NO",
    "on", "On", "ON", "off", "Off", "OFF",
    ".inf", ".Inf", ".INF", "+.inf", "-.inf", ".nan", ".NaN", ".NAN",
}
YAML_NUM_OR_DATE = re.compile(
    r"^(?:[-+]?(?:0|[1-9][0-9_]*)|0x[0-9a-fA-F_]+|0o?[0-7_]+|"
    r"[-+]?(?:[0-9][0-9_]*\.[0-9_]*(?:[eE][-+]?[0-9]+)?|\.[0-9_]+(?:[eE][-+]?[0-9]+)?|[0-9][0-9_]*[eE][-+]?[0-9]+)|"
    r"\d{4}-\d{2}-\d{2}(?:[Tt ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?)$"
)
DIRECT_MANIFESTS = (
    "plugin.json",
    ".antigravity-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
)
MARKETPLACES = (
    ".agents/plugins/marketplace.json",
    ".claude-plugin/marketplace.json",
    ".cursor-plugin/marketplace.json",
)
ANTIGRAVITY_MANIFEST_KEYS = {
    "$schema", "name", "displayName", "description", "version",
    "disabled", "logo", "suggestedPrompts", "skills", "author",
    "homepage", "repository", "license", "keywords", "extensions",
}


def _parse_nested_string_scalar(raw_val, line_no):
    if not raw_val or raw_val.startswith("#"):
        raise ValueError(f"line {line_no}: empty metadata value")
    if raw_val.startswith(("[", "{", ">", "|")):
        raise ValueError(f"line {line_no}: unsupported nested collection or block in metadata")
    if raw_val[0] in ('"', "'"):
        quote = raw_val[0]
        cur = raw_val[1:]
        pos = 0
        while pos < len(cur):
            if quote == '"' and cur[pos] == "\\":
                pos += 2
                continue
            if quote == "'" and cur[pos:pos + 2] == "''":
                pos += 2
                continue
            if cur[pos] == quote:
                inner = cur[:pos]
                trailing = cur[pos + 1:].strip()
                if trailing and not trailing.startswith("#"):
                    raise ValueError(f"line {line_no}: trailing content after closing quote")
                val = inner if quote == '"' else inner.replace("''", "'")
                if not val.strip():
                    raise ValueError(f"line {line_no}: metadata value must be non-empty")
                return val
            pos += 1
        raise ValueError(f"line {line_no}: unterminated quoted metadata value")

    plain = re.split(r"[ \t]#", raw_val, maxsplit=1)[0].rstrip()
    if not plain or plain in YAML_NON_STR_WORDS or YAML_NUM_OR_DATE.match(plain):
        raise ValueError(f"line {line_no}: metadata values must be strings")
    if re.search(r":(?:\s|$)", plain):
        raise ValueError(f"line {line_no}: unquoted ': ' in metadata value")
    return plain


def _extract_frontmatter_version(frontmatter):
    if not re.search(rf"^name: {re.escape(NAME)}$", frontmatter, re.MULTILINE):
        raise ValueError("expected Skill name in frontmatter")
    if not re.search(r"^description: +\S", frontmatter, re.MULTILINE):
        raise ValueError("expected non-empty Skill description in frontmatter")

    in_meta = False
    saw_meta = False
    meta_indent = None
    meta_entries = {}
    for idx, line in enumerate(frontmatter.splitlines(), start=1):
        if "\t" in line:
            raise ValueError(f"line {idx}: tab indentation is not allowed in frontmatter")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            top = KEY_LINE.match(line)
            if not top:
                raise ValueError(f"line {idx}: invalid top-level frontmatter entry")
            key_name, rest = top.group(1), (top.group(2) or "").strip()
            if key_name == "metadata":
                if rest and not rest.startswith("#"):
                    raise ValueError(f"line {idx}: expected 'metadata:' mapping header")
                if saw_meta:
                    raise ValueError(f"line {idx}: duplicate top-level 'metadata' key")
                in_meta = True
                saw_meta = True
                meta_indent = None
            else:
                if not rest or rest.startswith("#"):
                    raise ValueError(f"line {idx}: top-level key '{key_name}' must have an inline value")
                in_meta = False
            continue
        if in_meta:
            if meta_indent is None:
                meta_indent = indent
            elif indent != meta_indent:
                raise ValueError(f"line {idx}: inconsistent metadata indentation")
            km = KEY_LINE.match(line[indent:])
            if not km:
                raise ValueError(f"line {idx}: expected 'key: value' inside metadata")
            sub_key = km.group(1)
            if sub_key in meta_entries:
                raise ValueError(f"line {idx}: duplicate metadata.{sub_key} key")
            meta_entries[sub_key] = _parse_nested_string_scalar((km.group(2) or "").strip(), idx)
        else:
            raise ValueError(f"line {idx}: unexpected indented line outside metadata")

    if not saw_meta or not meta_entries:
        raise ValueError("expected frontmatter metadata.version matching X.Y.Z")
    version_val = meta_entries.get("version")
    if not version_val or not SEMVER.fullmatch(version_val):
        raise ValueError(f"expected frontmatter metadata.version matching X.Y.Z, got {version_val!r}")
    return version_val


def validate_public(root):
    root = Path(root).resolve()
    errors = []

    def problem(path, message):
        errors.append(f"{path}: {message}")

    def manifest(path):
        try:
            value = json.loads((root / path).read_text(encoding="utf-8"))
            if isinstance(value, dict):
                return value
        except (OSError, ValueError):
            pass
        problem(path, "expected a readable JSON object")
        return {}

    version_locations = {}
    for path in DIRECT_MANIFESTS:
        data = manifest(path)
        if data.get("name") != NAME or not isinstance(data.get("description"), str) or not data["description"].strip():
            problem(path, "expected the shared plugin name and a description")
        version = data.get("version")
        if not isinstance(version, str) or not SEMVER.fullmatch(version):
            problem(path, "expected a release version such as 0.1.0")
        else:
            version_locations[path] = version
        if path.startswith(".antigravity-plugin"):
            unknown = sorted(set(data) - ANTIGRAVITY_MANIFEST_KEYS)
            if unknown:
                problem(path, f"unexpected Antigravity manifest keys: {', '.join(unknown)}")
            logo = data.get("logo")
            if not isinstance(logo, str) or not (root / logo).is_file():
                problem(path, "expected a valid relative logo file path")
            display_name = data.get("displayName")
            if not isinstance(display_name, str) or not display_name.strip():
                problem(path, "expected a non-empty Antigravity displayName")
            prompts = data.get("suggestedPrompts")
            if prompts is not None and (
                not isinstance(prompts, list)
                or not 1 <= len(prompts) <= 3
                or not all(isinstance(p, str) and p.strip() for p in prompts)
            ):
                problem(path, "expected suggestedPrompts to contain 1 to 3 non-empty strings")
            if "repository" in data and not isinstance(data["repository"], str):
                problem(path, "expected Antigravity repository field to be a URL string")
        if path.startswith(".cursor-plugin"):
            if data.get("skills") != [f"./{SKILL.as_posix()}"]:
                problem(path, "expected the shared Skill path")
            logo = data.get("logo")
            if not isinstance(logo, str) or not (root / logo).is_file():
                problem(path, "expected a valid relative logo file path")
        if any(key in data for key in ("mcp", "mcpServers", "apps")):
            problem(path, "keep MCP connection configuration outside the public package")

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
            if not isinstance(entry_version, str) or not SEMVER.fullmatch(entry_version):
                problem(path, "expected Cursor marketplace plugin entry version such as 0.1.0")
            else:
                version_locations[path] = entry_version

    entry = root / SKILL / "SKILL.md"
    entry_rel = entry.relative_to(root)
    try:
        text = entry.read_text(encoding="utf-8")
        frontmatter = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
        if not frontmatter:
            problem(entry_rel, "expected YAML frontmatter delimiters")
        else:
            try:
                fm_version = _extract_frontmatter_version(frontmatter[1])
                version_locations[f"{entry_rel}#metadata.version"] = fm_version
            except ValueError as exc:
                problem(entry_rel, str(exc))

        body_releases = BODY_RELEASE.findall(text)
        if len(body_releases) != 1 or not SEMVER.fullmatch(body_releases[0]):
            problem(entry_rel, "expected exactly one 'Skill release: X.Y.Z' line")
        else:
            body_version = body_releases[0]
            version_locations[f"{entry_rel}#Skill release"] = body_version
            if "# Tripo Studio MCP" not in text:
                problem(entry_rel, "expected '# Tripo Studio MCP' heading")
            else:
                after_h1 = text.split("# Tripo Studio MCP", 1)[1].strip()
                if f"Skill release: {body_version}" not in after_h1[:100]:
                    problem(entry_rel, "expected 'Skill release: X.Y.Z' within 100 chars after '# Tripo Studio MCP'")

        for raw_link in openai_zip.markdown_links(text):
            parsed = urlsplit(raw_link)
            if not parsed.scheme and not parsed.netloc and parsed.fragment:
                problem(entry_rel, f"relative Skill link must omit #fragment: {raw_link}")
    except OSError:
        problem(entry_rel, "missing Skill entry point")

    if len(version_locations) == 7 and len(set(version_locations.values())) > 1:
        details = ", ".join(f"{k}={v}" for k, v in sorted(version_locations.items()))
        problem("version parity", f"expected identical version across all 7 locations ({details})")
    elif len(set(version_locations.values())) > 1:
        details = ", ".join(f"{k}={v}" for k, v in sorted(version_locations.items()))
        problem("version parity", f"versions differ across package metadata ({details})")

    for name in ("mcp.json", ".mcp.json", "mcp_config.json", ".app.json"):
        if (root / name).exists():
            problem(name, "keep MCP connection configuration outside the public package")

    paths = [root / name for name in ("README.md", "INSTALL.md", "plugin.json", *MARKETPLACES,
             ".antigravity-plugin/plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json")]
    paths.extend(p for p in (root / SKILL).rglob("*") if p.is_file() or p.is_symlink())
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
        for error in openai_zip.public_text_errors(text):
            problem(relative, error)
        if path.suffix != ".md":
            continue
        for raw in openai_zip.markdown_links(text):
            url = urlsplit(raw)
            if url.scheme or url.netloc:
                if url.scheme not in ("https", "mailto"):
                    problem(relative, "unsupported link scheme")
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            boundary = root / SKILL if path.is_relative_to(root / SKILL) else root
            if not target.is_relative_to(boundary) or not target.exists():
                problem(relative, f"missing or out-of-package reference {raw}")
            elif url.fragment and target.is_file() and target.suffix == ".md":
                if unquote(url.fragment) not in openai_zip.markdown_anchors(target.read_text(encoding="utf-8")):
                    problem(relative, f"missing heading reference {raw}")
    return errors


def validate(root):
    root = Path(root).resolve()
    errors = validate_public(root)
    # Check the actual upload layout without adding the directory version to Skill parity.
    try:
        openai_zip.build(root, check_only=True)
    except (ValueError, OSError) as exc:
        errors.append(f"openai-plugin: {exc}")
    return errors


def _run_self_tests():
    def write_fixture(base, ver="0.1.7"):
        for sub in (".agents/plugins", ".antigravity-plugin", ".claude-plugin", ".cursor-plugin",
                    "assets", "skills/tripo-studio-mcp/references"):
            (base / sub).mkdir(parents=True, exist_ok=True)
        (base / "assets/logo.png").write_text("logo", encoding="utf-8")
        (base / "README.md").write_text("# Tripo Studio MCP\n", encoding="utf-8")
        (base / "INSTALL.md").write_text("# Install\n", encoding="utf-8")
        (base / "plugin.json").write_text(
            json.dumps({"name": NAME, "version": ver, "description": "ok"}), encoding="utf-8")
        (base / ".claude-plugin/plugin.json").write_text(
            json.dumps({"name": NAME, "version": ver, "description": "ok"}), encoding="utf-8")
        (base / ".antigravity-plugin/plugin.json").write_text(
            json.dumps({"name": NAME, "displayName": "Tripo Studio", "version": ver,
                        "description": "ok", "logo": "assets/logo.png"}), encoding="utf-8")
        (base / ".cursor-plugin/plugin.json").write_text(
            json.dumps({"name": NAME, "version": ver, "description": "ok",
                        "logo": "assets/logo.png", "skills": ["./skills/tripo-studio-mcp"]}), encoding="utf-8")
        (base / ".agents/plugins/marketplace.json").write_text(
            json.dumps({"name": "tripo-studio", "plugins": [
                {"name": NAME, "source": {"source": "local", "path": "./"}}]}), encoding="utf-8")
        (base / ".claude-plugin/marketplace.json").write_text(
            json.dumps({"name": "tripo-studio", "plugins": [{"name": NAME, "source": "./"}]}), encoding="utf-8")
        (base / ".cursor-plugin/marketplace.json").write_text(
            json.dumps({"name": "tripo-studio", "plugins": [
                {"name": NAME, "source": "./", "version": ver}]}), encoding="utf-8")
        (base / "skills/tripo-studio-mcp/references/guide.md").write_text("# Guide\n", encoding="utf-8")
        (base / "skills/tripo-studio-mcp/SKILL.md").write_text(
            f'---\nname: {NAME}\ndescription: Valid Skill.\nmetadata:\n  version: "{ver}"\n---\n\n'
            f"# Tripo Studio MCP\n\nSkill release: {ver}\n\nSee [Guide](references/guide.md).\n",
            encoding="utf-8",
        )

    with tempfile.TemporaryDirectory(prefix="tripo-pkg-check-") as tmp:
        fx = Path(tmp).resolve()
        write_fixture(fx, "0.1.7")
        if validate_public(fx):
            raise AssertionError(f"expected clean fixture to pass, got {validate_public(fx)}")

        # 7-way drift checks: mutating any single one of the 7 version locations must fail validation.
        for manifest_rel in DIRECT_MANIFESTS:
            write_fixture(fx, "0.1.7")
            obj = json.loads((fx / manifest_rel).read_text(encoding="utf-8"))
            obj["version"] = "0.1.6"
            (fx / manifest_rel).write_text(json.dumps(obj), encoding="utf-8")
            if not any("version parity" in e for e in validate_public(fx)):
                raise AssertionError(f"expected 7-way version drift failure for {manifest_rel}")

        write_fixture(fx, "0.1.7")
        mp = json.loads((fx / ".cursor-plugin/marketplace.json").read_text(encoding="utf-8"))
        mp["plugins"][0]["version"] = "0.1.6"
        (fx / ".cursor-plugin/marketplace.json").write_text(json.dumps(mp), encoding="utf-8")
        if not any("version parity" in e for e in validate_public(fx)):
            raise AssertionError("expected 7-way version drift failure for .cursor-plugin/marketplace.json")

        for bad_skill in (
            f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: "0.1.6"\n---\n\n# Tripo Studio MCP\n\nSkill release: 0.1.7\n',
            f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: "0.1.7"\n---\n\n# Tripo Studio MCP\n\nSkill release: 0.1.6\n',
            f'---\nname: {NAME}\ndescription: Valid.\n---\n\n# Tripo Studio MCP\n\nSkill release: 0.1.7\n',
            f'---\nname: {NAME}\ndescription:\nmetadata:\n  version: "0.1.7"\n---\n\n# Tripo Studio MCP\n\nSkill release: 0.1.7\n',
            f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: "0.1.7"\n  version: "0.1.7"\n---\n\n# Tripo Studio MCP\n\nSkill release: 0.1.7\n',
            f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: 123\n---\n\n# Tripo Studio MCP\n\nSkill release: 0.1.7\n',
            f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: "0.1.7"\n---\n\n# Tripo Studio MCP\n\nSkill release:\n0.1.7\n',
            f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: "0.1.7"\n---\n\n# Tripo Studio MCP\n\n{"x" * 120}\n\nSkill release: 0.1.7\n',
            f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: "0.1.7"\n---\n\n# Tripo Studio MCP\n\nSkill release: 0.1.7\n\n[Guide](references/guide.md#guide)\n',
        ):
            write_fixture(fx, "0.1.7")
            (fx / "skills/tripo-studio-mcp/SKILL.md").write_text(bad_skill, encoding="utf-8")
            if not validate_public(fx):
                raise AssertionError(f"expected defect rejection for SKILL.md variant: {bad_skill!r}")

        for rel_target, bad_cjk_text in (
            (
                "skills/tripo-studio-mcp/SKILL.md",
                f'---\nname: {NAME}\ndescription: Valid.\nmetadata:\n  version: "0.1.7"\n---\n\n'
                "# Tripo Studio MCP\n\nSkill release: 0.1.7\n\nNote: \u63d0\u793a\uff1aexample\n",
            ),
            (
                "skills/tripo-studio-mcp/references/guide.md",
                "# Guide\n\nReply `\u5e2e\u6211\u66f4\u65b0` to upgrade.\n",
            ),
            (
                "skills/tripo-studio-mcp/references/guide.md",
                "# Guide\n\nEncoded CJK: %E4%B8%AD%E6%96%87\n",
            ),
        ):
            write_fixture(fx, "0.1.7")
            (fx / rel_target).write_text(bad_cjk_text, encoding="utf-8")
            errs = validate_public(fx)
            if not any("non-English CJK characters" in e for e in errs):
                raise AssertionError(f"expected CJK rejection for {rel_target}, got {errs}")


def _test_openai_zip(root):
    with tempfile.TemporaryDirectory(prefix="tripo-zip-check-") as tmp:
        fx = Path(tmp).resolve()
        shutil.copytree(root / "openai-plugin", fx / "openai-plugin")
        shutil.copytree(root / SKILL, fx / SKILL)
        (fx / "assets").mkdir()
        shutil.copyfile(root / "assets/logo.png", fx / "assets/logo.png")

        first = openai_zip.build(fx, fx / "first.zip")
        (fx / SKILL / ".DS_Store").touch()
        second = openai_zip.build(fx, fx / "second.zip")
        if first.read_bytes() != second.read_bytes():
            raise AssertionError("OpenAI ZIP must be reproducible and omit Finder metadata")

        (fx / SKILL / "extra.json").write_text("{}", encoding="utf-8")
        for relative, old, new in (
            (SKILL / "extra.json", "{}", "{invalid"),
            ("openai-plugin/plugin.json", "tripo-studio", "wrong-plugin"),
            ("openai-plugin/mcp.json", "studio-chatgpt", "wrong-client"),
            ("openai-plugin/agents/openai.yaml", "streamable_http", "stdio"),
            (SKILL / "references/workflows.md", "", "[Broken](../../outside.md)"),
            (SKILL / "references/delivery.md", "", "[Broken](workflows.md#unknown)"),
            (SKILL / "references/delivery.md", "", "devops.tripo3d.ai"),
            (SKILL / "SKILL.md", "", "%E4%B8%AD"),
        ):
            path = fx / relative
            original = path.read_text(encoding="utf-8")
            path.write_text(original.replace(old, new, 1), encoding="utf-8")
            try:
                openai_zip.build(fx, check_only=True)
            except ValueError:
                pass
            else:
                raise AssertionError(f"expected OpenAI ZIP rejection for {relative}")
            path.write_text(original, encoding="utf-8")
        if (fx / "dist").exists():
            raise AssertionError("--check-only created a dist directory")


if __name__ == "__main__":
    _run_self_tests()
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]).resolve()
    errors = validate(root)
    if errors:
        sys.exit("\n".join(errors))
    _test_openai_zip(root)
    print("Public Skill package checks passed")
    print("OpenAI templates, ZIP checks and self-tests passed")

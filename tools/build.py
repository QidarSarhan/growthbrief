"""Check GrowthBrief release inputs and build the portable skill ZIP."""

import argparse
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from types import ModuleType
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SKILL = "skills/growthbrief"
SCRIPT = f"{SKILL}/scripts/growthbrief.py"
FIXTURE = "examples/synthetic-brief.json"
DEMO = "docs/demo/growthbrief-output.txt"
ARCHIVE = "growthbrief-skill.zip"
READMES = ("README.md", "README.ar.md")
SKILL_FILES = (
    "SKILL.md", "agents/openai.yaml", "references/input-format.md",
    "references/limits.md", "scripts/growthbrief.py",
)
RELEASE_FILES = (
    ".github/workflows/ci.yml", ".gitignore", "CHANGELOG.md", "CONTRIBUTING.md",
    "LICENSE", "SECURITY.md", "product.json", DEMO, FIXTURE,
    *(f"docs/{name}.in" for name in READMES),
    *(f"{SKILL}/{name}" for name in SKILL_FILES),
    *(f"tests/test_{name}.py" for name in (
        "ad_copy", "build", "claims", "cli", "competitor", "input",
        "planning", "security", "seo",
    )),
    "tools/build.py",
)


class BuildError(ValueError):
    pass


def read_source(relative):
    """Read a fixed release input from the trusted checkout."""
    if relative not in RELEASE_FILES and relative not in READMES:
        raise BuildError("file is outside the release input list")
    path = ROOT / relative
    for entry in (*reversed(path.parents), path):
        info = entry.lstat()
        expected = stat.S_ISREG if entry == path else stat.S_ISDIR
        if (not expected(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise BuildError(f"invalid release path: {relative}")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if (opened.st_nlink != 1 or not stat.S_ISREG(opened.st_mode)
                or (os.name != "nt" and not os.path.samestat(info, opened))):
            raise BuildError(f"invalid release path: {relative}")
        raw = stream.read(256 * 1024 + 1)
        finished = os.fstat(stream.fileno())
        if (finished.st_nlink != 1 or not os.path.samestat(info, path.lstat())
                or opened.st_size != finished.st_size
                or opened.st_mtime_ns != finished.st_mtime_ns
                or opened.st_ctime_ns != finished.st_ctime_ns):
            raise BuildError(f"invalid release path: {relative}")
    if len(raw) > 256 * 1024:
        raise BuildError(f"release input exceeds size limit: {relative}")
    return raw.decode("utf-8").replace("\r\n", "\n")


def sync_readmes(sources, generate):
    for name in READMES:
        expected = sources[f"docs/{name}.in"]
        try:
            current = read_source(name)
        except FileNotFoundError:
            current = None
        if current == expected:
            continue
        if not generate:
            raise BuildError(f"run tools/build.py to regenerate {name}")
        stream = tempfile.NamedTemporaryFile(dir=ROOT, delete=False)
        temporary = Path(stream.name)
        try:
            with stream:
                stream.write(expected.encode("utf-8"))
            temporary.chmod(0o644)
            os.replace(temporary, ROOT / name)
        finally:
            temporary.unlink(missing_ok=True)


def skill_identity(source):
    match = re.match(
        r'\A---\nname: ([a-z0-9-]+)\ndescription: [^\n]+\n'
        r'license: ([^\n]+)\ncompatibility: [^\n]+\nmetadata:\n'
        r'  version: "([0-9]+\.[0-9]+\.[0-9]+)"\n---\n',
        source,
    )
    if match is None:
        raise BuildError("invalid skill frontmatter")
    return match.groups()


def agent_descriptor(product):
    return (
        "interface:\n"
        f"  display_name: {json.dumps(product['display_name'])}\n"
        f"  short_description: {json.dumps(product['short_description'])}\n"
        f"  default_prompt: {json.dumps(product['default_prompt'])}\n"
        "policy:\n"
        "  allow_implicit_invocation: false\n"
    )


def check_metadata(sources):
    name, license_id, version = skill_identity(sources[f"{SKILL}/SKILL.md"])
    product = json.loads(sources["product.json"])
    if not isinstance(product, dict):
        raise BuildError("product metadata must be an object")
    if (name, license_id) != ("growthbrief", "Apache-2.0") or any(
        product.get(key) != value
        for key, value in (("name", name), ("license", license_id), ("version", version))
    ):
        raise BuildError("product and skill identity differ")
    for key in ("display_name", "short_description", "default_prompt"):
        if not isinstance(product.get(key), str):
            raise BuildError(f"{key} must be a string")
    if (product.get("allow_implicit_invocation") is not False
            or "$growthbrief" not in product["default_prompt"].split()):
        raise BuildError("skill must require explicit invocation")
    if sources[f"{SKILL}/agents/openai.yaml"] != agent_descriptor(product):
        raise BuildError("agent descriptor differs from product metadata")
    heading = re.search(r"^## ([0-9]+\.[0-9]+\.[0-9]+)\b", sources["CHANGELOG.md"], re.M)
    if heading is None or heading.group(1) != version:
        raise BuildError("changelog and skill versions differ")
    return version


def check_tag(tag, version):
    if tag is not None and tag != f"v{version}":
        raise BuildError("expected tag differs from skill version")


def demo_excerpt(artifacts):
    first_move = next(
        (line for line in artifacts["30-day-plan.md"].splitlines() if line.startswith("### 1. ")),
        None,
    )
    ledger = json.loads(artifacts["claim-ledger.json"])
    claim = next((item for item in ledger["claims"] if item["id"] == "prep-time"), None)
    if first_move is None or claim is None or ledger["synthetic"] is not True:
        raise BuildError("synthetic demo markers are missing")
    return (
        f"SYNTHETIC — expected demo excerpt\n{first_move}\n\n"
        f"{artifacts['ad-copy.md']}\n"
        f"{claim['id']}: {claim['status']} — {claim['text']}\n"
    )


def check_demo(sources, renderer):
    brief = renderer.parse_brief(sources[FIXTURE].encode("utf-8"))
    if not brief["synthetic"] or demo_excerpt(renderer.build_artifacts(brief)) != sources[DEMO]:
        raise BuildError(f"synthetic demo drift: {DEMO}")


def make_zip(sources):
    entries = {f"growthbrief/{name}": sources[f"{SKILL}/{name}"] for name in SKILL_FILES}
    entries["growthbrief/LICENSE"] = sources["LICENSE"]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, content in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            mode = 0o755 if name.endswith(".py") else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, content.encode("utf-8"))
    return buffer.getvalue()


def write_dist(renderer, sources):
    with renderer.workspace_parent(("dist",), "output") as (parent, parent_fd, name, recheck):
        renderer.require_absent(parent, parent_fd, name)
        renderer.stage_and_publish(parent, parent_fd, name, recheck, [(ARCHIVE, make_zip(sources))])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--dist", action="store_true")
    parser.add_argument("--expect-tag")
    args = parser.parse_args(argv)
    if args.dist and args.expect_tag is None:
        parser.error("--dist requires --expect-tag")
    try:
        if Path.cwd().resolve() != ROOT:
            raise BuildError("run from the product root")
        sources = {relative: read_source(relative) for relative in RELEASE_FILES}
        check_tag(args.expect_tag, check_metadata(sources))
        path = str(ROOT / SCRIPT)
        growthbrief = ModuleType("_growthbrief_release_renderer")
        growthbrief.__file__ = path
        code = compile(sources[SCRIPT], path, "exec", dont_inherit=True)
        previous = sys.modules.get(growthbrief.__name__)
        sys.modules[growthbrief.__name__] = growthbrief
        try:
            exec(code, growthbrief.__dict__)
        finally:
            if previous is None:
                del sys.modules[growthbrief.__name__]
            else:
                sys.modules[growthbrief.__name__] = previous

        required = ("parse_brief", "build_artifacts")
        if args.dist:
            required += ("workspace_parent", "require_absent", "stage_and_publish")
        exports = vars(growthbrief)
        brief_error = exports.get("BriefError")
        if (not isinstance(brief_error, type) or not issubclass(brief_error, Exception)
                or not all(callable(exports.get(name)) for name in required)):
            raise BuildError("incomplete release renderer")

        try:
            check_demo(sources, growthbrief)
            sync_readmes(sources, generate=not (args.check or args.dist))
            if args.dist:
                write_dist(growthbrief, sources)
        except brief_error as error:
            raise BuildError("; ".join(item.code for item in error.errors)) from None
    except (OSError, ValueError, TypeError, KeyError, RecursionError, SyntaxError) as error:
        message = str(error) if isinstance(error, BuildError) else "invalid or unreadable release input"
        print(f"build: {message}", file=sys.stderr)
        return 2
    print(f"build: wrote dist/{ARCHIVE}" if args.dist else "build: release inputs and demo excerpt match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

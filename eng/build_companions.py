"""Prepare optional directory submissions from a tested release. No uploads."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def build(release, output):
    manifest = ROOT / ".claude-plugin/plugin.json"
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    plugin = release / f"validated-world-plugin-{version}.zip"
    digest = hashlib.sha256(plugin.read_bytes()).hexdigest()
    if f"{digest}  {plugin.name}" not in (release / "SHA256SUMS.txt").read_text().splitlines():
        raise ValueError("Unexpected plugin checksum")
    output.mkdir(parents=True, exist_ok=False)
    claude = output / f"validated-world-claude-{version}.zip"
    agensi = output / f"validated-world-impact-review-{version}.zip"
    with ZipFile(plugin) as source, ZipFile(claude, "x", ZIP_DEFLATED) as target:
        if json.loads(source.read("plugin.json"))["version"] != version:
            raise ValueError("Mismatched plugin versions")
        target.write(manifest, ".claude-plugin/plugin.json")
        for name in source.namelist():
            if name in ("README.md", "LICENSE", "document_format.md") or name.startswith(("skills/", "docs/")):
                target.writestr(name, source.read(name))
    with ZipFile(agensi, "x", ZIP_DEFLATED) as target:
        target.write(ROOT / "packaging/agensi/SKILL.md", "SKILL.md")
        target.write(ROOT / "LICENSE", "LICENSE")
    with ZipFile(claude) as archive:
        for name in (".claude-plugin/plugin.json", "skills/validated-world/scripts/validated_world.py",
                     "skills/validated-world/SKILL.md", "skills/validated-world/src/validated_world/mcp.py"):
            archive.getinfo(name)
    for archive in (claude, agensi):
        with ZipFile(archive) as package:
            if package.testzip():
                raise ValueError("Invalid archive")
        print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.release, args.output)

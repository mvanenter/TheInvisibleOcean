"""Review staged publication files before they reach a remote."""
import json
import subprocess
from pathlib import PurePosixPath


def git(*args):
    return subprocess.check_output(["git", *args])


def main():
    manifest = "configuration/public-blobs.json"
    entries = git("ls-files", "--stage", "-z").decode().split("\0")
    staged = {}
    for entry in filter(None, entries):
        meta, path = entry.split("\t", 1)
        mode, oid, stage = meta.split()
        if stage != "0" or mode not in {"100644", "100755"}:
            raise SystemExit(f"Review non-regular or unresolved file: {path}")
        staged[path] = oid

    if manifest not in staged:
        raise SystemExit("Missing staged publication manifest")
    approved = json.loads(git("show", ":" + manifest))

    errors = []
    for path, oid in staged.items():
        if path in {manifest, ".gitignore", ".gitattributes", ".githooks/pre-commit"}:
            continue
        p = PurePosixPath(path)
        if p.parts[0] in {"docs", "assets", "results", "configuration"}:
            if approved.get(path) != oid:
                errors.append(path)
        elif p.suffix not in {".md", ".py"} and p.name != "requirements.txt":
            if not (p.parts[0] == "prompts" and path.endswith("-redacted.txt")):
                errors.append(path)

    method = "Documentation/METHODOLOGY.md"
    citation = git("show", ":" + method).decode() if method in staged else ""
    if not all(term in citation for term in (
        "UNEP-WCMC and IUCN (2024)", "World Database on Protected Areas (WDPA)",
        "December 2024", "December 2023", "https://www.protectedplanet.net/",
    )):
        errors.append("Missing WDPA citation in " + method)
    if errors:
        raise SystemExit("Publication review required before commit:\n" + "\n".join(errors))
    print("PASS staged publication files and WDPA citation")


if __name__ == "__main__":
    main()

"""Write a semantic version to the VERSION file at the repository root.

Called by @semantic-release/exec in the "prepare" step:

    python publish/bump_version.py ${nextRelease.version}
"""

import argparse
import re
import sys
from pathlib import Path

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)

REPO_ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = REPO_ROOT / "VERSION"


def bump(version: str, version_file: Path = VERSION_FILE) -> str:
    """Validate ``version`` and write it to ``version_file``; return the written version."""
    version = version.strip().removeprefix("v")
    if not SEMVER_RE.match(version):
        raise ValueError(f"not a valid semantic version: {version!r}")
    version_file.write_text(version + "\n", encoding="utf-8", newline="\n")
    return version


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write a new semantic version to VERSION.")
    parser.add_argument("version", help="new version, e.g. 1.2.3 (a leading 'v' is accepted)")
    parser.add_argument("--file", type=Path, default=VERSION_FILE, help="target file")
    args = parser.parse_args(argv)

    old = args.file.read_text(encoding="utf-8").strip() if args.file.exists() else "none"
    try:
        new = bump(args.version, args.file)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"VERSION: {old} -> {new}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

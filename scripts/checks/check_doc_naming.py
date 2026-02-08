#!/usr/bin/env python
"""
Validate SSOT doc naming conventions.

Rules:
- Non-ADR docs use a single numeric prefix: NN_TITLE.md.
- No duplicate numeric prefixes inside NN_* folders (e.g., 04_CONNECTORS/04_01_*).
- README.md, NOTICE.md, DOC_REGISTRY.md are exempt.
- ADRs follow ADR-###-TITLE.md (plus ADR_* index/template files).
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Set

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False



NAME_RE = re.compile(r"^\d{2}_[A-Z0-9][A-Z0-9_]*\.md$")
ADR_RE = re.compile(r"^ADR-\d{3}-[A-Z0-9_-]+\.md$")
DOUBLE_PREFIX_RE = re.compile(r"^\d{2}_\d{2}_")

ALLOW_ROOT = {"README.md", "NOTICE.md", "DOC_REGISTRY.md"}
ALLOW_ADR = {
    "README.md",
    "ADR_TEMPLATE.md",
    "ADR_INDEX.md",
    "ADR_DEPENDENCY_MAP.md",
    "ADR_AUDIT_REPORT.md",
}


def iter_md_files(root: Path, exclude_dirs: Set[str]) -> Iterable[Path]:
    for path in root.rglob("*.md"):
        if exclude_dirs and any(part in exclude_dirs for part in path.parts):
            continue
        if is_translation_backup(path):
            continue
        yield path


def is_translation_backup(path: Path) -> bool:
    return any(part.startswith("translation-backup") for part in path.parts)


def should_skip(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    if rel.startswith("adr/"):
        return path.name in ALLOW_ADR or ADR_RE.match(path.name) is not None
    return path.name in ALLOW_ROOT or path.name == "README.md"


def validate_naming(path: Path, root: Path) -> List[str]:
    errors: List[str] = []
    if should_skip(path, root):
        return errors

    if not NAME_RE.match(path.name):
        errors.append(f"Invalid file name: {path.relative_to(root).as_posix()}")
        return errors

    if DOUBLE_PREFIX_RE.match(path.name):
        errors.append(f"Double numeric prefix: {path.relative_to(root).as_posix()}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate SSOT doc naming conventions.")
    parser.add_argument(
        "--root",
        default="docs/ssot",
        help="Root directory to scan (default: docs/ssot).",
    )
    args = parser.parse_args()

    root = Path(args.root)
    if not root.is_absolute():
        root = (Path(__file__).resolve().parents[2] / root).resolve()
    if not root.exists():
        print(f"Root not found: {root}", file=sys.stderr)
        return 2

    errors: List[str] = []
    for path in iter_md_files(root, exclude_dirs={"archives"}):
        errors.extend(validate_naming(path, root))

    if errors:
        print("Doc naming validation errors:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Doc naming validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

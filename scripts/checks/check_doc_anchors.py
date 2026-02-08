#!/usr/bin/env python
"""
Check internal markdown anchor links in docs/ssot.

Exit codes:
  0: no broken links
  1: broken links found
  2: usage error
"""
import argparse
import re
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set
from typing import Tuple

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



HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def strip_code_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def slugify_heading(text: str) -> str:
    text = re.sub(r"\s+#*\s*$", "", text).strip()
    text = re.sub(r"<[^>]+>", "", text)
    slug = text.lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"\s+", "-", slug.strip())
    slug = re.sub(r"-{2,}", "-", slug)
    return slug


def iter_md_files(
    root: Path,
    include_archives: bool,
    include_translation_backup: bool,
    exclude_dirs: Set[str],
) -> Iterable[Path]:
    for path in root.rglob("*.md"):
        if exclude_dirs and any(part in exclude_dirs for part in path.parts):
            continue
        if not include_archives and "archives" in path.parts:
            continue
        if is_translation_backup(path) and not include_translation_backup:
            continue
        yield path


def build_heading_slugs(md_files: Iterable[Path]) -> Dict[Path, Set[str]]:
    heading_slugs: Dict[Path, Set[str]] = {}
    for path in md_files:
        used: Dict[str, int] = {}
        slugs: Set[str] = set()
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            match = HEADING_RE.match(line)
            if not match:
                continue
            slug = slugify_heading(match.group(2))
            base = slug
            count = used.get(base, 0)
            if count:
                slug = f"{base}-{count}"
            used[base] = count + 1
            slugs.add(slug)
        heading_slugs[path.resolve()] = slugs
    return heading_slugs


def is_external(target: str) -> bool:
    return bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", target))


def should_skip_file_target(file_part: str) -> bool:
    if file_part and Path(file_part).suffix and not file_part.lower().endswith(".md"):
        return True
    return False


def is_translation_backup(path: Path) -> bool:
    return any(part.startswith("translation-backup") for part in path.parts)


def find_broken_links(
    md_files: Iterable[Path],
    heading_slugs: Dict[Path, Set[str]],
) -> List[Tuple[Path, str, str]]:
    broken: List[Tuple[Path, str, str]] = []
    for path in md_files:
        text = strip_code_fences(path.read_text(encoding="utf-8-sig"))
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip()
            if not target or is_external(target):
                continue
            if "#" in target:
                file_part, anchor = target.split("#", 1)
            else:
                file_part, anchor = target, ""
            if file_part and "?" in file_part:
                file_part = file_part.split("?", 1)[0]
            if should_skip_file_target(file_part):
                continue

            if file_part == "":
                target_path = path.resolve()
            else:
                target_path = (path.parent / file_part).resolve()

            if not target_path.exists():
                broken.append((path, target, "missing file"))
                continue
            if anchor:
                anchor_norm = anchor.lower()
                if anchor_norm not in heading_slugs.get(target_path, set()):
                    broken.append((path, target, f"missing anchor in {target_path}"))
    return broken


def resolve_root(root_value: str) -> Path:
    candidate = Path(root_value)
    if candidate.is_absolute():
        return candidate
    repo_root = Path(__file__).resolve().parents[2]
    return (repo_root / candidate).resolve()


def main() -> int:
    parser = argparse.ArgumentParser(description="Check internal markdown anchors.")
    parser.add_argument(
        "--root",
        default="docs/ssot",
        help="Root directory to scan (default: docs/ssot).",
    )
    parser.add_argument(
        "--include-archives",
        action="store_true",
        help="Include archives/ in scan.",
    )
    parser.add_argument(
        "--include-translation-backup",
        action="store_true",
        help="Include translation-backup snapshots when scanning archives.",
    )
    parser.add_argument(
        "--exclude-dirs",
        default=(
            ".git,.venv,.backups,.idea,.tox,.mypy_cache,.pytest_cache,.ruff_cache,"
            "__pycache__,node_modules,.cache,.eggs"
        ),
        help="Comma-separated directory names to exclude from scanning.",
    )
    parser.add_argument(
        "--only-readmes",
        action="store_true",
        help="Only scan README files under the root.",
    )
    args = parser.parse_args()

    root = resolve_root(args.root)
    if not root.exists():
        print(f"Root not found: {root}")
        return 2

    exclude_dirs = {
        part for part in (p.strip() for p in args.exclude_dirs.split(",")) if part
    }

    if args.only_readmes:
        md_files = [
            path
            for path in root.rglob("README.md")
            if (args.include_archives or "archives" not in path.parts)
            and (args.include_translation_backup or not is_translation_backup(path))
            and not (exclude_dirs and any(part in exclude_dirs for part in path.parts))
        ]
    else:
        md_files = list(
            iter_md_files(
                root,
                args.include_archives,
                args.include_translation_backup,
                exclude_dirs,
            )
        )

    heading_slugs = build_heading_slugs(md_files)
    broken = find_broken_links(md_files, heading_slugs)

    if not broken:
        print("No broken anchors found.")
        return 0

    print("Broken anchor references:")
    for src, target, reason in broken:
        print(f"- {src} -> {target} ({reason})")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

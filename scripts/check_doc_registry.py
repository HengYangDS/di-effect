#!/usr/bin/env python
"""
Validate DOC_REGISTRY coverage and consistency.

Exit codes:
  0: registry is valid
  1: registry errors found
  2: usage error
"""
import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set
from typing import Tuple


DOC_ID_RE = re.compile(r"^DOC-[A-Z]+-\d{3}$")
ALLOWED_STATUS = {"Active", "Draft", "Superseded"}


@dataclass(frozen=True)
class RegistryEntry:
    doc_id: str
    path: str
    role: str
    status: str
    notes: str


def resolve_root(root_value: str) -> Path:
    candidate = Path(root_value)
    if candidate.is_absolute():
        return candidate
    repo_root = Path(__file__).resolve().parents[1]
    return (repo_root / candidate).resolve()


def iter_md_files(root: Path, exclude_dirs: Set[str]) -> Iterable[Path]:
    for path in root.rglob("*.md"):
        if exclude_dirs and any(part in exclude_dirs for part in path.parts):
            continue
        if is_translation_backup(path):
            continue
        yield path


def is_translation_backup(path: Path) -> bool:
    return any(part.startswith("translation-backup") for part in path.parts)


def domain_from_path(rel_path: str) -> str:
    if "/" not in rel_path:
        return "ROOT"
    if rel_path.startswith("core/"):
        return "CORE"
    if rel_path.startswith("adr/"):
        return "ADR"
    if rel_path.startswith("planning/"):
        return "PLAN"
    if rel_path.startswith("guides/data-platform/"):
        return "DATA"
    if rel_path.startswith("guides/"):
        return "GUIDE"
    return "ROOT"


def parse_registry(path: Path) -> List[RegistryEntry]:
    entries: List[RegistryEntry] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        parts = [part.strip() for part in line.strip().strip("|").split("|")]
        if len(parts) < 5:
            continue
        if parts[0] in {"Doc ID", "---"} or parts[0].startswith("---"):
            continue
        doc_id, rel_path, role, status, notes = parts[:5]
        if not doc_id or not rel_path:
            continue
        entries.append(
            RegistryEntry(
                doc_id=doc_id,
                path=rel_path,
                role=role,
                status=status,
                notes=notes,
            )
        )
    return entries


def validate_registry(entries: List[RegistryEntry]) -> List[str]:
    errors: List[str] = []
    seen_ids: Dict[str, str] = {}
    seen_paths: Dict[str, str] = {}
    for entry in entries:
        if not DOC_ID_RE.match(entry.doc_id):
            errors.append(f"Invalid Doc ID format: {entry.doc_id}")
        domain = entry.doc_id.split("-")[1] if "-" in entry.doc_id else ""
        expected_domain = domain_from_path(entry.path)
        if domain != expected_domain:
            errors.append(
                f"Doc ID domain mismatch: {entry.doc_id} -> {entry.path} "
                f"(expected {expected_domain})"
            )
        if entry.status not in ALLOWED_STATUS:
            errors.append(
                f"Invalid status for {entry.doc_id}: {entry.status} "
                f"(allowed: {', '.join(sorted(ALLOWED_STATUS))})"
            )
        if entry.doc_id in seen_ids:
            errors.append(
                f"Duplicate Doc ID: {entry.doc_id} "
                f"({seen_ids[entry.doc_id]} and {entry.path})"
            )
        if entry.path in seen_paths:
            errors.append(
                f"Duplicate path: {entry.path} "
                f"({seen_paths[entry.path]} and {entry.doc_id})"
            )
        seen_ids[entry.doc_id] = entry.path
        seen_paths[entry.path] = entry.doc_id
    return errors


def validate_coverage(entries: List[RegistryEntry], root: Path) -> List[str]:
    errors: List[str] = []
    registry_paths = {entry.path for entry in entries}
    for path in iter_md_files(root, exclude_dirs={"archives"}):
        rel = path.relative_to(root).as_posix()
        if rel not in registry_paths:
            errors.append(f"Missing registry entry for: {rel}")
    for entry in entries:
        entry_path = root / entry.path
        if not entry_path.exists():
            errors.append(f"Registry path missing on disk: {entry.path}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate DOC_REGISTRY coverage.")
    parser.add_argument(
        "--root",
        default="docs/ssot",
        help="Root directory to scan (default: docs/ssot).",
    )
    parser.add_argument(
        "--registry",
        default="docs/ssot/DOC_REGISTRY.md",
        help="Registry file path (default: docs/ssot/DOC_REGISTRY.md).",
    )
    args = parser.parse_args()

    root = resolve_root(args.root)
    registry = resolve_root(args.registry)
    if not root.exists():
        print(f"Root not found: {root}", file=sys.stderr)
        return 2
    if not registry.exists():
        print(f"Registry not found: {registry}", file=sys.stderr)
        return 2

    entries = parse_registry(registry)
    if not entries:
        print("Registry contains no entries.", file=sys.stderr)
        return 1

    errors = []
    errors.extend(validate_registry(entries))
    errors.extend(validate_coverage(entries, root))

    if errors:
        print("DOC_REGISTRY validation errors:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("DOC_REGISTRY validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

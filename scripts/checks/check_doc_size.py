#!/usr/bin/env python3
"""
Check documentation file sizes against soft and hard thresholds.

Per guidelines.md Section 3.3: Production code soft threshold 500 lines, hard threshold 750 lines.
Documentation follows similar cohesion principles.

Thresholds:
- Soft threshold: 500 lines (warning)
- Hard threshold: 750 lines (error for non-exception docs)
- Exceptions: Reference docs (glossaries, cheatsheets), audit artifacts, tutorials

Usage:
    python scripts/checks/check_doc_size.py
    python scripts/checks/check_doc_size.py --fail-on-warnings
    python scripts/checks/check_doc_size.py --warn-only
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from scripts._shared._script_utils import repo_root
from scripts._shared._script_utils import normalize_path
from scripts._shared._text_io import read_text

# ============================================================================
# Config
# ============================================================================

SOFT_THRESHOLD = 500  # Warning threshold
HARD_THRESHOLD = 750  # Error threshold
DEFAULT_MAX_JOBS = 8

# Files exempt from size limits (reference docs, audit artifacts, tutorials)
SIZE_EXEMPTIONS = {
    '03_GLOSSARY.md',  # Glossary by nature
    '02_DEVELOPER_CHEATSHEET.md',  # Cheatsheet by nature
    '01_QUICK_REFERENCE.md',  # Quick ref by nature
    'ADR_AUDIT_REPORT.md',  # Audit artifact
    '00_AUDIT_REPORT.md',  # Audit artifact
    '01_QUICK_START.md',  # Tutorial flow - OK to be comprehensive
    '02_LIFECYCLE_DIAGNOSTICS.md',  # Comprehensive reference - OK
    '16_QUANT_PLATFORM_BLUEPRINT.md',  # Reference blueprint - OK
    '02_OVERVIEW.md',  # Overview doc - OK to be comprehensive
    '90_APPENDIX.md',  # Large appendix - reference artifact
    '04_RELIABILITY_INTEGRATION.md',  # Comprehensive integration reference
    '02_MIGRATION_GUIDE.md',  # Migration reference - OK to be comprehensive
    '02_DI_SYSTEM.md',  # Core system reference
    '01_LAYERS_DSL.md',  # Core DSL reference
    '08_APPLICATION_PATTERNS.md',  # Patterns catalog
    '01_CORE_TYPES_SPEC.md',  # Core types reference
    '03_SQL_DOLPHINDB.md',  # Connector reference
    '06_GOVERNANCE_OBSERVABILITY.md',  # Governance reference
}

# ============================================================================
# Helpers
# ============================================================================


def _load_path_exemptions(ssot_root: Path) -> Set[str]:
    path = ssot_root / '.size_exemptions.txt'
    if not path.exists():
        return set()
    try:
        lines = read_text(path, encoding='utf-8').splitlines()
    except OSError:
        return set()
    exemptions = set()
    for line in lines:
        entry = line.strip()
        if not entry or entry.startswith('#'):
            continue
        exemptions.add(entry.replace('\\', '/'))
    return exemptions


class _DocSizeChecker:
    """Check documentation file sizes."""

    def __init__(self, docs_root: Path, *, paths: Optional[List[Path]] = None):
        self.docs_root = docs_root
        self.ssot_root = docs_root / 'ssot'
        self.paths = paths or []
        self.path_exemptions = _load_path_exemptions(self.ssot_root)
        self.warnings: List[Tuple[Path, int]] = []
        self.errors: List[Tuple[Path, int]] = []
        self.checked_files = 0

    def check_all(self, *, jobs: int = 0) -> bool:
        """Check all markdown files in docs/ssot."""
        if not self.ssot_root.exists():
            print(f'ERROR: SSOT directory not found at {self.ssot_root}')
            return False

        md_files = _resolve_md_files(self.docs_root, self.ssot_root, self.paths)
        self.checked_files = len(md_files)

        if not md_files:
            return True

        worker_count = _resolve_jobs(jobs, len(md_files))
        if worker_count <= 1:
            for md_file in md_files:
                self._apply_result(_classify_file(md_file, self.ssot_root, self.path_exemptions))
            return len(self.errors) == 0

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = {
                executor.submit(
                    _classify_file,
                    md_file,
                    self.ssot_root,
                    self.path_exemptions,
                ): md_file
                for md_file in md_files
            }
            for future in as_completed(futures):
                self._apply_result(future.result())

        return len(self.errors) == 0

    def _apply_result(self, result: Optional[Tuple[str, Path, int]]) -> None:
        if result is None:
            return
        kind, file_path, line_count = result
        if kind == 'error':
            self.errors.append((file_path, line_count))
        elif kind == 'warning':
            self.warnings.append((file_path, line_count))

    def print_report(self) -> None:
        """Print size check report."""
        print('\n' + '=' * 80)
        print('DOCUMENTATION SIZE CHECK REPORT')
        print('=' * 80)
        print(f'\nFiles checked: {self.checked_files}')
        print(f'Soft threshold: {SOFT_THRESHOLD} lines (warning)')
        print(f'Hard threshold: {HARD_THRESHOLD} lines (error)')
        print(f'\nExempt files: {len(SIZE_EXEMPTIONS) + len(self.path_exemptions)}')

        if self.errors:
            print(f'\n{"=" * 80}')
            print(f'OVERSIZED DOCUMENTS - HARD LIMIT EXCEEDED ({len(self.errors)}):')
            print('=' * 80)
            print('\nThese documents exceed the 750-line hard threshold and MUST be split:')
            for file_path, line_count in sorted(self.errors, key=lambda x: -x[1]):
                rel_path = file_path.relative_to(self.docs_root)
                print(f'  {line_count:4d} lines - {rel_path}')

        if self.warnings:
            print(f'\n{"=" * 80}')
            print(f'LARGE DOCUMENTS - SOFT LIMIT EXCEEDED ({len(self.warnings)}):')
            print('=' * 80)
            print('\nThese documents exceed the 500-line soft threshold.')
            print('Consider splitting for better maintainability:')
            for file_path, line_count in sorted(self.warnings, key=lambda x: -x[1]):
                rel_path = file_path.relative_to(self.docs_root)
                print(f'  {line_count:4d} lines - {rel_path}')

        if not self.errors and not self.warnings:
            print('\n[OK] ALL DOCUMENTS WITHIN SIZE LIMITS')
        elif not self.errors:
            print(f'\n[WARNING] {len(self.warnings)} documents exceed soft threshold')
        else:
            print(f'\n[ERROR] {len(self.errors)} documents exceed hard threshold')


def _resolve_md_files(docs_root: Path, ssot_root: Path, paths: List[Path]) -> List[Path]:
    if not paths:
        return list(ssot_root.rglob('*.md'))
    expanded: List[Path] = []
    seen = set()
    for path in paths:
        if str(path).startswith('--'):
            continue
        resolved = normalize_path(path, docs_root.parent)
        if resolved.is_dir():
            candidates = resolved.rglob('*.md')
        elif resolved.suffix.lower() == '.md':
            candidates = [resolved]
        else:
            continue
        for candidate in candidates:
            try:
                candidate.relative_to(ssot_root)
            except ValueError:
                continue
            if candidate not in seen:
                seen.add(candidate)
                expanded.append(candidate)
    return expanded


def _classify_file(
    file_path: Path,
    ssot_root: Path,
    path_exemptions: Set[str],
) -> Optional[Tuple[str, Path, int]]:
    rel_path = file_path.relative_to(ssot_root).as_posix()
    if file_path.name in SIZE_EXEMPTIONS or rel_path in path_exemptions:
        return None
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            line_count = sum(1 for _ in f)
    except UnicodeDecodeError:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            line_count = sum(1 for _ in f)
    if line_count >= HARD_THRESHOLD:
        return 'error', file_path, line_count
    if line_count >= SOFT_THRESHOLD:
        return 'warning', file_path, line_count
    return None


def _resolve_jobs(jobs: int, total: int) -> int:
    if total <= 1:
        return total
    if jobs > 0:
        return min(jobs, total)
    cpu_count = os.cpu_count() or 1
    return max(1, min(DEFAULT_MAX_JOBS, cpu_count, total))


def _parse_jobs(argv: List[str]) -> int:
    for idx, arg in enumerate(argv):
        if arg in ('--jobs', '-j') and idx + 1 < len(argv):
            try:
                return max(0, int(argv[idx + 1]))
            except ValueError:
                return 0
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Main entry point."""
    docs_root = repo_root() / 'docs'

    if not docs_root.exists():
        print(f'ERROR: docs/ directory not found at {docs_root}')
        return 1

    paths = [Path(item) for item in sys.argv[1:] if not item.startswith('--')]
    jobs = _parse_jobs(sys.argv)
    fail_on_warnings = '--fail-on-warnings' in sys.argv
    warn_only = '--warn-only' in sys.argv

    checker = _DocSizeChecker(docs_root, paths=paths)
    success = checker.check_all(jobs=jobs)
    checker.print_report()

    if fail_on_warnings and checker.warnings:
        return 1

    if warn_only:
        return 0

    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())

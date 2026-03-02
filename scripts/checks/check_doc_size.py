#!/usr/bin/env python3
"""Check documentation file sizes against soft and hard thresholds.

Per rules/guidelines/context_rationale.md (3.3 Quality): Production code soft threshold 500 lines,
hard threshold 750 lines.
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

import sys
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.docs.paths import resolve_worker_count
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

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
    """Load path exemptions."""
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
        exemptions.add(normalize_slash_path(entry))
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
            emit_line(f'ERROR: SSOT directory not found at {self.ssot_root}')
            return False

        md_files = resolve_doc_paths(
            self.ssot_root,
            paths=self.paths,
            repo_root=self.docs_root.parent,
            extensions=('.md',),
        )
        self.checked_files = len(md_files)

        if not md_files:
            return True

        worker_count = resolve_worker_count(jobs, len(md_files), default_max=DEFAULT_MAX_JOBS)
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
        emit_line('\n' + '=' * 80)
        emit_line('DOCUMENTATION SIZE CHECK REPORT')
        emit_line('=' * 80)
        emit_line(f'\nFiles checked: {self.checked_files}')
        emit_line(f'Soft threshold: {SOFT_THRESHOLD} lines (warning)')
        emit_line(f'Hard threshold: {HARD_THRESHOLD} lines (error)')
        emit_line(f'\nExempt files: {len(SIZE_EXEMPTIONS) + len(self.path_exemptions)}')

        if self.errors:
            emit_line(f'\n{"=" * 80}')
            emit_line(f'OVERSIZED DOCUMENTS - HARD LIMIT EXCEEDED ({len(self.errors)}):')
            emit_line('=' * 80)
            emit_line('\nThese documents exceed the 750-line hard threshold and MUST be split:')
            for file_path, line_count in sorted(self.errors, key=lambda x: -x[1]):
                rel_path = file_path.relative_to(self.docs_root)
                emit_line(f'  {line_count:4d} lines - {rel_path}')

        if self.warnings:
            emit_line(f'\n{"=" * 80}')
            emit_line(f'LARGE DOCUMENTS - SOFT LIMIT EXCEEDED ({len(self.warnings)}):')
            emit_line('=' * 80)
            emit_line('\nThese documents exceed the 500-line soft threshold.')
            emit_line('Consider splitting for better maintainability:')
            for file_path, line_count in sorted(self.warnings, key=lambda x: -x[1]):
                rel_path = file_path.relative_to(self.docs_root)
                emit_line(f'  {line_count:4d} lines - {rel_path}')

        if not self.errors and not self.warnings:
            emit_line('\n[OK] ALL DOCUMENTS WITHIN SIZE LIMITS')
        elif not self.errors:
            emit_line(f'\n[WARNING] {len(self.warnings)} documents exceed soft threshold')
        else:
            emit_line(f'\n[ERROR] {len(self.errors)} documents exceed hard threshold')


def _classify_file(
    file_path: Path,
    ssot_root: Path,
    path_exemptions: Set[str],
) -> Optional[Tuple[str, Path, int]]:
    """Classify file."""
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


def _parse_jobs(argv: List[str]) -> int:
    """Parse jobs."""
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
        emit_line(f'ERROR: docs/ directory not found at {docs_root}')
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

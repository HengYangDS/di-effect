#!/usr/bin/env python3
"""Check documentation file sizes against soft and hard thresholds.

Per doc size policy defaults: documentation soft threshold 800 lines,
hard threshold 1200 lines.
Documentation follows similar cohesion principles.

Thresholds:
- Soft threshold: 800 lines (warning)
- Hard threshold: 1200 lines (error for non-exception docs)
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

from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.docs.paths import resolve_worker_count
from di_effect_tooling.repo.doc_size_policy import DOC_SIZE_DEFAULT_MAX_JOBS
from di_effect_tooling.repo.doc_size_policy import DOC_SIZE_EXEMPT_FILENAMES
from di_effect_tooling.repo.doc_size_policy import DOC_SIZE_HARD_THRESHOLD
from di_effect_tooling.repo.doc_size_policy import DOC_SIZE_PATH_EXEMPTIONS_FILENAME
from di_effect_tooling.repo.doc_size_policy import DOC_SIZE_SOFT_THRESHOLD
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SOFT_THRESHOLD = DOC_SIZE_SOFT_THRESHOLD
HARD_THRESHOLD = DOC_SIZE_HARD_THRESHOLD
DEFAULT_MAX_JOBS = DOC_SIZE_DEFAULT_MAX_JOBS

# Files exempt from size limits (reference docs, audit artifacts, tutorials)
SIZE_EXEMPTIONS = set(DOC_SIZE_EXEMPT_FILENAMES)

# ============================================================================
# Helpers
# ============================================================================


def _load_path_exemptions(ssot_root: Path) -> Set[str]:
    """Load path exemptions."""
    path = ssot_root / DOC_SIZE_PATH_EXEMPTIONS_FILENAME
    if not path.exists():
        return set()
    try:
        lines = read_lines(path, encoding='utf-8')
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
        self.scan_root = docs_root
        self.paths = paths or []
        self.path_exemptions = _load_path_exemptions(self.docs_root)
        self.warnings: List[Tuple[Path, int]] = []
        self.errors: List[Tuple[Path, int]] = []
        self.checked_files = 0

    def check_all(self, *, jobs: int = 0) -> bool:
        """Check all markdown files in docs."""
        if not self.scan_root.exists():
            return False

        md_files = resolve_doc_paths(
            self.scan_root,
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
                self._apply_result(_classify_file(md_file, self.scan_root, self.path_exemptions))
            return len(self.errors) == 0

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = {
                executor.submit(
                    _classify_file,
                    md_file,
                    self.scan_root,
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


def _sorted_doc_entries(entries: List[Tuple[Path, int]], docs_root: Path) -> List[Tuple[Path, int]]:
    """Return deterministically sorted doc-size entries."""
    return sorted(entries, key=lambda item: (-item[1], item[0].relative_to(docs_root).as_posix()))


def _render_doc_size_bullets(entries: List[Tuple[Path, int]], docs_root: Path) -> List[str]:
    """Render doc-size bullets as stable repo-relative lines."""
    bullets = []
    for file_path, line_count in _sorted_doc_entries(entries, docs_root):
        rel_path = file_path.relative_to(docs_root).as_posix()
        bullets.append('{0} ({1} lines)'.format(rel_path, line_count))
    return bullets


def _render_doc_size_report(
    checker: _DocSizeChecker,
    *,
    fail_on_warnings: bool,
    warn_only: bool,
) -> str:
    """Render one structured documentation-size report."""
    status = 'failed' if checker.errors else 'warning'
    enforcement = (
        'warn-only' if warn_only else 'fail-on-warnings' if fail_on_warnings else 'default'
    )
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', status),
                ('Enforcement', enforcement),
                ('Files checked', checker.checked_files),
                ('Soft threshold', '{0} lines'.format(SOFT_THRESHOLD)),
                ('Hard threshold', '{0} lines'.format(HARD_THRESHOLD)),
                ('Exemptions', len(SIZE_EXEMPTIONS) + len(checker.path_exemptions)),
                ('Hard-limit violations', len(checker.errors)),
                ('Soft-limit warnings', len(checker.warnings)),
            ],
        )
    ]
    if checker.errors:
        sections.append(
            render_section(
                'Hard-limit violations',
                body=[
                    'These documents exceed the hard threshold and should be split or moved behind a tracked exemption.'
                ],
                bullets=_render_doc_size_bullets(checker.errors, checker.docs_root),
            )
        )
    if checker.warnings:
        sections.append(
            render_section(
                'Soft-limit warnings',
                body=[
                    'These documents exceed the soft threshold and should be reviewed before they become hard-limit violations.'
                ],
                bullets=_render_doc_size_bullets(checker.warnings, checker.docs_root),
            )
        )
    sections.append(
        render_section(
            'Hint',
            bullets=[
                'split large docs by topic and keep reference-style exceptions in the tracked size exemption policy'
            ],
        )
    )
    return render_report('Documentation size', sections)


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
        with open_text(file_path, encoding='utf-8') as f:
            line_count = sum(1 for _ in f)
    except UnicodeDecodeError:
        with open_text(file_path, encoding='utf-8') as f:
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
        emit_check_error(
            'Documentation size',
            reason='docs directory not found: {0}'.format(docs_root.as_posix()),
        )
        return 1

    paths = [Path(item) for item in sys.argv[1:] if not item.startswith('--')]
    jobs = _parse_jobs(sys.argv)
    fail_on_warnings = '--fail-on-warnings' in sys.argv
    warn_only = '--warn-only' in sys.argv

    checker = _DocSizeChecker(docs_root, paths=paths)
    success = checker.check_all(jobs=jobs)
    if not checker.checked_files:
        emit_check_success('Documentation size', detail='no markdown files to check')
        return 0

    if not checker.errors and not checker.warnings:
        emit_check_success(
            'Documentation size',
            detail='all checked documents are within configured size thresholds',
        )
        return 0

    emit_report(
        _render_doc_size_report(
            checker,
            fail_on_warnings=fail_on_warnings,
            warn_only=warn_only,
        ),
        level='error' if checker.errors else 'warning',
    )

    if fail_on_warnings and checker.warnings:
        return 1

    if warn_only:
        return 0

    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())

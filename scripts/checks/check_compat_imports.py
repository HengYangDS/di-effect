"""Reject disallowed ``di_effect_compat`` import paths."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_DISALLOWED_MODULES
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_EXTRA_PATHS
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_IMPORT_LINE_PATTERN
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN
from di_effect_tooling.repo.compat_imports_policy import COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DISALLOWED_MODULES = set(COMPAT_IMPORTS_DISALLOWED_MODULES)
DISALLOWED_DOT_PATTERN = COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN
IMPORT_LINE_PATTERN = COMPAT_IMPORTS_IMPORT_LINE_PATTERN
BACKPORT_IMPORT_PATTERN = COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN
STDLIB_IMPORT_PATTERN = COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN
SCRIPT_TOML_IMPORT_PATTERN = COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN
EXTRA_PATHS = COMPAT_IMPORTS_EXTRA_PATHS

# ============================================================================
# Helpers
# ============================================================================


def _iter_python_files(root: Path) -> Iterable[Path]:
    """Yield Python files under the provided root."""
    return iter_repo_paths_by_suffix(root, suffixes=['.py'])


def _check_line_imports(line: str) -> List[str]:
    """Return disallowed compat import names from a line."""
    match = IMPORT_LINE_PATTERN.match(line)
    if not match:
        return []
    payload = match.group(1)
    raw = payload.split('#', 1)[0]
    offenders = []
    for chunk in raw.split(','):
        name = chunk.strip().split(' as ', 1)[0].strip()
        if name in DISALLOWED_MODULES:
            offenders.append(name)
    return offenders


def _scan_file(path: Path, *, is_script: bool) -> List[Tuple[int, str]]:
    """Scan a file for disallowed compat/backport imports."""
    hits: List[Tuple[int, str]] = []
    if 'di_effect_compat' in path.parts:
        return hits
    try:
        content = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        content = read_text(path, encoding='utf-8', errors='ignore')
    for idx, line in enumerate(content.splitlines(), start=1):
        if DISALLOWED_DOT_PATTERN.search(line):
            hits.append((idx, line.rstrip()))
            continue
        offenders = _check_line_imports(line)
        if offenders:
            hits.append((idx, line.rstrip()))
            continue
        if BACKPORT_IMPORT_PATTERN.match(line):
            hits.append((idx, line.rstrip()))
            continue
        if STDLIB_IMPORT_PATTERN.match(line):
            hits.append((idx, line.rstrip()))
            continue
        if is_script and SCRIPT_TOML_IMPORT_PATTERN.match(line):
            hits.append((idx, line.rstrip()))
    return hits


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the compat import policy check."""
    root = repo_root()
    targets: List[Path] = []
    for src in package_src_paths(root):
        targets.append(src)
    for extra in EXTRA_PATHS:
        extra_path = root / extra
        if extra_path.exists():
            targets.append(extra_path)

    violations: List[Tuple[Path, int, str]] = []
    for base in targets:
        is_script = base.name == 'scripts'
        for path in _iter_python_files(base):
            for line_no, line in _scan_file(path, is_script=is_script):
                violations.append((path, line_no, line))

    if violations:
        emit_line('Compat import violations detected:', file=sys.stderr)
        for path, line_no, line in violations:
            rel = path.relative_to(root)
            emit_line(f'- {rel}:{line_no}: {line}', file=sys.stderr)
        emit_line('Use di_effect_compat.<capability> modules instead.', file=sys.stderr)
        emit_line('Do not import backport packages directly outside compat.', file=sys.stderr)
        emit_line('Do not use dataclasses; use di_effect_compat.attrs instead.', file=sys.stderr)
        emit_line(
            'Scripts must use di_effect_stdlib.config.loaders.files.load_toml_file for TOML parsing.',
            file=sys.stderr,
        )
        return 1

    emit_line('Compat import check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

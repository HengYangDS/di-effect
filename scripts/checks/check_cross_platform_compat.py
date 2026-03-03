"""Guard cross-platform compatibility for core repo workflows."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_SUFFIXES = (
    '.py',
    '.toml',
    '.json',
    '.yml',
    '.yaml',
    '.md',
    '.rst',
    '.txt',
    '.sh',
    '.template',
)
ROOT_SCAN_GLOBS = ('Makefile',)

BASH_SHEBANG = re.compile(r'^#!\s*/(?:usr/bin/env\s+)?(?:bash|sh)\b')
SHEBANG_GUARD_PREFIXES = ('scripts/', '.githooks/', '.config/ci/')

LEGACY_LITERAL_FIXES: Tuple[Tuple[str, str], ...] = (
    ('makefile-ci.sh.template', 'makefile-ci.py.template'),
    ('.githooks/_cleanup-branches.sh', '.githooks/_cleanup_branches.py'),
)
LEGACY_LITERAL_ALLOW_PREFIXES = (
    'changes/',
    'docs/ssot/archives/',
)
LEGACY_LITERAL_ALLOW_EXACT_PATHS = (
    'scripts/checks/check_cross_platform_compat.py',
    'tests/unit/scripts/test_check_cross_platform_compat.py',
)

PLATFORM_AGNOSTIC_MAKE_PATTERNS = (
    re.compile(r'platform-agnostic.*`make\s+ci`', re.IGNORECASE),
    re.compile(r'full local ci-equivalent gate:\s*`make\s+ci`', re.IGNORECASE),
)

DOC_FIX_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (
        re.compile(r'(?m)^- Local platform-agnostic baseline gate:\s*`make ci`\.\s*$'),
        '- Local platform-agnostic baseline gate: '
        '`python -m scripts.run.run_ci_pipeline --mode full`\n'
        '  (optional alias: `make ci`).',
    ),
    (
        re.compile(r'(?m)^- Full local CI-equivalent gate:\s*`make ci`\s*$'),
        '- Full local CI-equivalent gate: '
        '`python -m scripts.run.run_ci_pipeline --mode full`\n'
        '  (optional alias: `make ci`)',
    ),
    (
        re.compile(r'(?m)^(\| Full local gate\s+\|\s+)`make ci`(\s+\|.*)$'),
        r'\1`python -m scripts.run.run_ci_pipeline --mode full`\2',
    ),
)

# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Iterate text-like files relevant to cross-platform policy."""
    scanned = iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES)
    scanned.extend(iter_paths_by_root_glob(root, ROOT_SCAN_GLOBS))
    seen = set()
    ordered: List[Path] = []
    for path in scanned:
        if path in seen:
            continue
        seen.add(path)
        ordered.append(path)
    return sorted(ordered)


def _is_legacy_reference_allowed(rel_path: str) -> bool:
    """Return True when legacy literal mentions are allowed for historical files."""
    if rel_path in LEGACY_LITERAL_ALLOW_EXACT_PATHS:
        return True
    return any(rel_path.startswith(prefix) for prefix in LEGACY_LITERAL_ALLOW_PREFIXES)


def _collect_file_issues(path: Path, root: Path) -> List[str]:
    """Collect compatibility issues for one file."""
    try:
        rel_path = path.relative_to(root).as_posix()
    except ValueError:
        return []
    try:
        content = read_text(path, encoding='utf-8-sig', errors='replace')
    except OSError:
        return []

    lines = content.splitlines()
    issues: List[str] = []

    if rel_path.startswith('.config/ci/') and rel_path.endswith('.sh.template'):
        issues.append(
            f'{rel_path}:1 legacy shell template is not allowed; use a Python entrypoint template'
        )

    if rel_path.startswith(SHEBANG_GUARD_PREFIXES):
        first_line = lines[0] if lines else ''
        if BASH_SHEBANG.search(first_line):
            issues.append(
                f'{rel_path}:1 bash/shebang script detected in a cross-platform guarded path'
            )

    for line_no, line in enumerate(lines, 1):
        for legacy, replacement in LEGACY_LITERAL_FIXES:
            if legacy in line and not _is_legacy_reference_allowed(rel_path):
                issues.append(
                    f'{rel_path}:{line_no} references legacy literal "{legacy}" '
                    f'(use "{replacement}")'
                )

    if rel_path.endswith('.md'):
        for line_no, line in enumerate(lines, 1):
            for pattern in PLATFORM_AGNOSTIC_MAKE_PATTERNS:
                if pattern.search(line):
                    issues.append(
                        f'{rel_path}:{line_no} platform-agnostic wording must not rely solely on `make ci`'
                    )

    if rel_path == 'scripts/run/run_gitleaks_local.py' and (
        'Linux/macOS (bash):' not in content or 'Windows (PowerShell):' not in content
    ):
        issues.append(
            f'{rel_path}:1 gitleaks install hints must include both Linux/macOS and Windows'
        )

    if rel_path == 'Makefile':
        if 'scripts.run.run_ci_pipeline --mode full' not in content:
            issues.append(
                f'{rel_path}:1 ci target must delegate to scripts.run.run_ci_pipeline --mode full'
            )
        if 'scripts.run.run_ci_pipeline --mode fast' not in content:
            issues.append(
                f'{rel_path}:1 ci-fast target must delegate to scripts.run.run_ci_pipeline --mode fast'
            )

    return issues


def _collect_issues(root: Path) -> List[str]:
    """Collect all compatibility issues."""
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        issues.extend(_collect_file_issues(path, root))
    return issues


def _apply_safe_fixes(content: str) -> tuple:
    """Apply known-safe text fixes and return updated content + replacement count."""
    updated = content
    replacements = 0
    for old, new in LEGACY_LITERAL_FIXES:
        count = updated.count(old)
        if count == 0:
            continue
        updated = updated.replace(old, new)
        replacements += count
    for pattern, replacement in DOC_FIX_PATTERNS:
        updated, count = pattern.subn(replacement, updated)
        replacements += count
    return updated, replacements


def _apply_fixes(root: Path) -> List[str]:
    """Apply safe fixes and return modified relative paths."""
    modified: List[str] = []
    for path in _iter_scan_paths(root):
        try:
            rel_path = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if _is_legacy_reference_allowed(rel_path):
            continue
        try:
            original = read_text(path, encoding='utf-8-sig', errors='replace')
        except OSError:
            continue
        updated, replacements = _apply_safe_fixes(original)
        if replacements <= 0 or updated == original:
            continue
        write_text(path, updated, encoding='utf-8', newline='\n')
        modified.append(rel_path)
    return modified


def _parse_args(argv: Sequence[str]) -> tuple:
    """Parse CLI args."""
    apply_fixes = False
    for arg in argv:
        if arg == '--fix':
            apply_fixes = True
            continue
        raise SystemExit(f'Unsupported argument: {arg}')
    return apply_fixes


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] = ()) -> int:
    """CLI entrypoint."""
    args = list(argv) if argv else list(sys.argv[1:])
    apply_fixes = _parse_args(args)
    root = repo_root()

    if apply_fixes:
        modified = _apply_fixes(root)
        if modified:
            emit_line('Applied cross-platform safe fixes:')
            for rel_path in modified:
                emit_line(f'- {rel_path}')
        else:
            emit_line('No cross-platform safe fixes were needed.')

    issues = _collect_issues(root)
    if issues:
        emit_line('Cross-platform compatibility issues detected:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line('Run with --fix to apply known-safe replacements for common drift patterns.')
        return 1

    emit_line('Cross-platform compatibility check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

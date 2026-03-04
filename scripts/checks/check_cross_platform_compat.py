"""Guard cross-platform compatibility for core repo workflows."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_toml_file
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
CONFIG_REL_PATH = Path('.config/ci/cross-platform-compat.toml')
DEFAULT_REPORT_PATH = Path('var/reports/compliance/cross-platform-compat.json')

DEFAULT_SCAN_SUFFIXES = (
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
DEFAULT_ROOT_SCAN_GLOBS = ('justfile',)
DEFAULT_BASH_SHEBANG_PATTERN = r'^#!\s*/(?:usr/bin/env\s+)?(?:bash|sh)\b'
DEFAULT_SHEBANG_GUARD_PREFIXES = ('scripts/', '.githooks/', '.config/ci/')
DEFAULT_LEGACY_LITERAL_FIXES = (
    ('makefile-ci.sh.template', 'justfile-ci.py.template'),
    ('makefile-ci.py.template', 'justfile-ci.py.template'),
    ('.githooks/_cleanup-branches.sh', '.githooks/_cleanup_branches.py'),
)
DEFAULT_LEGACY_LITERAL_ALLOW_PREFIXES = (
    'changes/',
    'docs/ssot/archives/',
)
DEFAULT_LEGACY_LITERAL_ALLOW_EXACT_PATHS = (
    '.config/ci/cross-platform-compat.toml',
    'scripts/checks/check_cross_platform_compat.py',
    'tests/unit/scripts/test_check_cross_platform_compat.py',
)
DEFAULT_PLATFORM_AGNOSTIC_MAKE_PATTERNS = (
    r'platform-agnostic.*`(?:make|just)\s+ci`',
    r'full local ci-equivalent gate:\s*`(?:make|just)\s+ci`',
)
DEFAULT_DOC_FIX_ENTRIES = (
    (
        r'(?m)^- Local platform-agnostic baseline gate:\s*`(?:make|just) ci`\.\s*$',
        '- Local platform-agnostic baseline gate: '
        '`python -m scripts.run.run_ci_pipeline --mode full`\n'
        '  (optional alias: `just ci`).',
    ),
    (
        r'(?m)^- Full local CI-equivalent gate:\s*`(?:make|just) ci`\s*$',
        '- Full local CI-equivalent gate: '
        '`python -m scripts.run.run_ci_pipeline --mode full`\n'
        '  (optional alias: `just ci`)',
    ),
    (
        r'(?m)^(\| Full local gate\s+\|\s+)`(?:make|just) ci`(\s+\|.*)$',
        r'\1`python -m scripts.run.run_ci_pipeline --mode full`\2',
    ),
)
DEFAULT_GITLEAKS_HINTS_REL_PATH = 'scripts/run/run_gitleaks_local.py'
DEFAULT_GITLEAKS_HINT_TOKENS = (
    'Linux/macOS (bash):',
    'Windows (PowerShell):',
)
DEFAULT_JUSTFILE_REL_PATH = 'justfile'
DEFAULT_JUSTFILE_REQUIRED_TOKENS = (
    'scripts.run.run_ci_pipeline --mode full',
    'scripts.run.run_ci_pipeline --mode fast',
)


def _compile_regex(pattern: str, *, label: str) -> re.Pattern:
    """Compile one regex pattern with contextual errors."""
    try:
        return re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        raise SystemExit(f'Invalid regex for {label}: {pattern!r} ({exc})') from exc


def _compile_doc_regex(pattern: str, *, label: str) -> re.Pattern:
    """Compile one doc-fix regex pattern with contextual errors."""
    try:
        return re.compile(pattern)
    except re.error as exc:
        raise SystemExit(f'Invalid regex for {label}: {pattern!r} ({exc})') from exc


def _as_str_tuple(value: Any, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Normalize a generic sequence of strings into a tuple."""
    if not isinstance(value, (list, tuple)):
        return tuple(fallback)
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        stripped = item.strip()
        if not stripped:
            continue
        items.append(stripped)
    return tuple(items) if items else tuple(fallback)


def _as_fix_pairs(
    value: Any, *, fallback: Sequence[Tuple[str, str]]
) -> Tuple[Tuple[str, str], ...]:
    """Normalize fix pair config as tuple[(old, new), ...]."""
    if not isinstance(value, (list, tuple)):
        return tuple(fallback)
    pairs: List[Tuple[str, str]] = []
    for entry in value:
        if not isinstance(entry, (list, tuple)) or len(entry) != 2:
            continue
        old, new = entry
        if not isinstance(old, str) or not isinstance(new, str):
            continue
        old_token = old.strip()
        new_token = new.strip()
        if not old_token or not new_token:
            continue
        pairs.append((old_token, new_token))
    return tuple(pairs) if pairs else tuple(fallback)


def _as_doc_fix_entries(
    value: Any,
    *,
    fallback: Sequence[Tuple[str, str]],
) -> Tuple[Tuple[str, str], ...]:
    """Normalize doc-fix entries into tuple[(pattern, replacement), ...]."""
    if not isinstance(value, (list, tuple)):
        return tuple(fallback)
    entries: List[Tuple[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        pattern = item.get('pattern')
        replacement = item.get('replacement')
        if not isinstance(pattern, str) or not isinstance(replacement, str):
            continue
        pattern_text = pattern.strip()
        if not pattern_text:
            continue
        entries.append((pattern_text, replacement))
    return tuple(entries) if entries else tuple(fallback)


def _build_rules(payload: Dict[str, Any], *, config_path: Optional[Path]) -> Dict[str, Any]:
    """Build runtime rules from payload + defaults."""
    scan = payload.get('scan', {}) if isinstance(payload, dict) else {}
    shebang = payload.get('shebang', {}) if isinstance(payload, dict) else {}
    legacy = payload.get('legacy', {}) if isinstance(payload, dict) else {}
    content = payload.get('content', {}) if isinstance(payload, dict) else {}

    scan_suffixes = _as_str_tuple(scan.get('suffixes'), fallback=DEFAULT_SCAN_SUFFIXES)
    root_scan_globs = _as_str_tuple(scan.get('root_globs'), fallback=DEFAULT_ROOT_SCAN_GLOBS)
    shebang_guard_prefixes = _as_str_tuple(
        shebang.get('guard_prefixes'),
        fallback=DEFAULT_SHEBANG_GUARD_PREFIXES,
    )
    legacy_literal_fixes = _as_fix_pairs(
        legacy.get('fix_pairs'),
        fallback=DEFAULT_LEGACY_LITERAL_FIXES,
    )
    legacy_allow_prefixes = _as_str_tuple(
        legacy.get('allow_prefixes'),
        fallback=DEFAULT_LEGACY_LITERAL_ALLOW_PREFIXES,
    )
    legacy_allow_exact_paths = _as_str_tuple(
        legacy.get('allow_exact_paths'),
        fallback=DEFAULT_LEGACY_LITERAL_ALLOW_EXACT_PATHS,
    )
    platform_agnostic_patterns_raw = _as_str_tuple(
        content.get('platform_agnostic_make_patterns'),
        fallback=DEFAULT_PLATFORM_AGNOSTIC_MAKE_PATTERNS,
    )
    doc_fix_entries_raw = _as_doc_fix_entries(
        payload.get('doc_fix'),
        fallback=DEFAULT_DOC_FIX_ENTRIES,
    )

    bash_shebang_pattern = str(shebang.get('regex') or DEFAULT_BASH_SHEBANG_PATTERN).strip()
    if not bash_shebang_pattern:
        bash_shebang_pattern = DEFAULT_BASH_SHEBANG_PATTERN

    gitleaks_hints_rel_path = str(
        content.get('gitleaks_hints_rel_path') or DEFAULT_GITLEAKS_HINTS_REL_PATH
    ).strip()
    if not gitleaks_hints_rel_path:
        gitleaks_hints_rel_path = DEFAULT_GITLEAKS_HINTS_REL_PATH

    gitleaks_hint_tokens = _as_str_tuple(
        content.get('gitleaks_required_tokens'),
        fallback=DEFAULT_GITLEAKS_HINT_TOKENS,
    )

    justfile_rel_path = str(
        content.get('justfile_rel_path')
        or content.get('makefile_rel_path')
        or DEFAULT_JUSTFILE_REL_PATH
    ).strip()
    if not justfile_rel_path:
        justfile_rel_path = DEFAULT_JUSTFILE_REL_PATH

    justfile_required_tokens = _as_str_tuple(
        content.get('justfile_required_tokens') or content.get('makefile_required_tokens'),
        fallback=DEFAULT_JUSTFILE_REQUIRED_TOKENS,
    )

    platform_agnostic_patterns = tuple(
        _compile_regex(pattern, label='content.platform_agnostic_make_patterns')
        for pattern in platform_agnostic_patterns_raw
    )
    doc_fix_patterns = tuple(
        (_compile_doc_regex(pattern, label='doc_fix.pattern'), replacement)
        for pattern, replacement in doc_fix_entries_raw
    )

    return {
        'config_path': config_path,
        'scan_suffixes': scan_suffixes,
        'root_scan_globs': root_scan_globs,
        'bash_shebang': _compile_doc_regex(bash_shebang_pattern, label='shebang.regex'),
        'shebang_guard_prefixes': shebang_guard_prefixes,
        'legacy_literal_fixes': legacy_literal_fixes,
        'legacy_allow_prefixes': legacy_allow_prefixes,
        'legacy_allow_exact_paths': legacy_allow_exact_paths,
        'platform_agnostic_patterns': platform_agnostic_patterns,
        'doc_fix_patterns': doc_fix_patterns,
        'gitleaks_hints_rel_path': gitleaks_hints_rel_path,
        'gitleaks_hint_tokens': gitleaks_hint_tokens,
        'justfile_rel_path': justfile_rel_path,
        'justfile_required_tokens': justfile_required_tokens,
    }


DEFAULT_RULES = _build_rules({}, config_path=None)


def _load_rules(root: Path) -> Dict[str, Any]:
    """Load rules from config file with fallback defaults."""
    config_path = root / CONFIG_REL_PATH
    if not config_path.is_file():
        return DEFAULT_RULES
    payload = load_toml_file(str(config_path))
    return _build_rules(payload, config_path=config_path)


# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path, *, rules: Optional[Dict[str, Any]] = None) -> Iterable[Path]:
    """Iterate text-like files relevant to cross-platform policy."""
    active = rules or DEFAULT_RULES
    scanned = iter_repo_paths_by_suffix(root, suffixes=active['scan_suffixes'])
    scanned.extend(iter_paths_by_root_glob(root, active['root_scan_globs']))
    seen = set()
    ordered: List[Path] = []
    for path in scanned:
        if path in seen:
            continue
        seen.add(path)
        ordered.append(path)
    return sorted(ordered)


def _is_legacy_reference_allowed(rel_path: str, *, rules: Optional[Dict[str, Any]] = None) -> bool:
    """Return True when legacy literal mentions are allowed for historical files."""
    active = rules or DEFAULT_RULES
    if rel_path in active['legacy_allow_exact_paths']:
        return True
    return any(rel_path.startswith(prefix) for prefix in active['legacy_allow_prefixes'])


def _collect_file_issues(
    path: Path,
    root: Path,
    *,
    rules: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Collect compatibility issues for one file."""
    active = rules or DEFAULT_RULES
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

    if rel_path.startswith(active['shebang_guard_prefixes']):
        first_line = lines[0] if lines else ''
        if active['bash_shebang'].search(first_line):
            issues.append(
                f'{rel_path}:1 bash/shebang script detected in a cross-platform guarded path'
            )

    for line_no, line in enumerate(lines, 1):
        for legacy, replacement in active['legacy_literal_fixes']:
            if legacy in line and not _is_legacy_reference_allowed(rel_path, rules=active):
                issues.append(
                    f'{rel_path}:{line_no} references legacy literal "{legacy}" '
                    f'(use "{replacement}")'
                )

    if rel_path.endswith('.md'):
        for line_no, line in enumerate(lines, 1):
            for pattern in active['platform_agnostic_patterns']:
                if pattern.search(line):
                    issues.append(
                        f'{rel_path}:{line_no} platform-agnostic wording must not rely solely on `just ci`'
                    )

    if rel_path == active['gitleaks_hints_rel_path']:
        missing = [token for token in active['gitleaks_hint_tokens'] if token not in content]
        if missing:
            issues.append(
                f'{rel_path}:1 gitleaks install hints missing required tokens: {", ".join(missing)}'
            )

    if rel_path == active['justfile_rel_path']:
        for token in active['justfile_required_tokens']:
            if token not in content:
                issues.append(
                    f'{rel_path}:1 justfile missing required CI delegate token: "{token}"'
                )

    return issues


def _collect_issues(root: Path, *, rules: Optional[Dict[str, Any]] = None) -> List[str]:
    """Collect all compatibility issues."""
    active = rules or DEFAULT_RULES
    issues: List[str] = []
    for path in _iter_scan_paths(root, rules=active):
        issues.extend(_collect_file_issues(path, root, rules=active))
    return issues


def _apply_safe_fixes(content: str, *, rules: Optional[Dict[str, Any]] = None) -> tuple:
    """Apply known-safe text fixes and return updated content + replacement count."""
    active = rules or DEFAULT_RULES
    updated = content
    replacements = 0
    for old, new in active['legacy_literal_fixes']:
        count = updated.count(old)
        if count == 0:
            continue
        updated = updated.replace(old, new)
        replacements += count
    for pattern, replacement in active['doc_fix_patterns']:
        updated, count = pattern.subn(replacement, updated)
        replacements += count
    return updated, replacements


def _apply_fixes(root: Path, *, rules: Optional[Dict[str, Any]] = None) -> List[str]:
    """Apply safe fixes and return modified relative paths."""
    active = rules or DEFAULT_RULES
    modified: List[str] = []
    for path in _iter_scan_paths(root, rules=active):
        try:
            rel_path = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if _is_legacy_reference_allowed(rel_path, rules=active):
            continue
        try:
            original = read_text(path, encoding='utf-8-sig', errors='replace')
        except OSError:
            continue
        updated, replacements = _apply_safe_fixes(original, rules=active)
        if replacements <= 0 or updated == original:
            continue
        write_text(path, updated, encoding='utf-8', newline='\n')
        modified.append(rel_path)
    return modified


def _resolve_report_path(raw: Optional[str], root: Path) -> Optional[Path]:
    """Resolve report path from CLI value."""
    if raw is None:
        return None
    candidate = Path(raw)
    return candidate if candidate.is_absolute() else (root / candidate)


def _build_report_payload(
    *,
    root: Path,
    rules: Dict[str, Any],
    modified: Sequence[str],
    issues: Sequence[str],
) -> Dict[str, Any]:
    """Build JSON report payload."""
    config_path = rules.get('config_path')
    config_rel = None
    if isinstance(config_path, Path):
        with_context = str(config_path)
        try:
            with_context = config_path.relative_to(root).as_posix()
        except ValueError:
            with_context = str(config_path)
        config_rel = with_context
    return {
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'ok': len(issues) == 0,
        'issues': list(issues),
        'issue_count': len(issues),
        'applied_fixes': list(modified),
        'applied_fix_count': len(modified),
        'config_path': config_rel,
    }


def _write_report(report_path: Path, payload: Dict[str, Any]) -> None:
    """Write JSON report payload to disk."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        report_path,
        json.dumps(payload, ensure_ascii=True, indent=2) + '\n',
        encoding='utf-8',
        newline='\n',
    )


def _parse_args(argv: Sequence[str]) -> tuple:
    """Parse CLI args."""
    apply_fixes = False
    report_path: Optional[str] = None
    idx = 0
    while idx < len(argv):
        arg = argv[idx]
        if arg == '--fix':
            apply_fixes = True
            idx += 1
            continue
        if arg == '--report-path':
            if idx + 1 >= len(argv):
                raise SystemExit('--report-path requires a value')
            report_path = argv[idx + 1]
            idx += 2
            continue
        raise SystemExit(f'Unsupported argument: {arg}')
    return apply_fixes, report_path


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] = ()) -> int:
    """CLI entrypoint."""
    args = list(argv) if argv else list(sys.argv[1:])
    apply_fixes, report_arg = _parse_args(args)
    root = repo_root()
    rules = _load_rules(root)
    report_path = _resolve_report_path(report_arg, root)
    modified: List[str] = []

    if apply_fixes:
        modified = _apply_fixes(root, rules=rules)
        if modified:
            emit_line('Applied cross-platform safe fixes:')
            for rel_path in modified:
                emit_line(f'- {rel_path}')
        else:
            emit_line('No cross-platform safe fixes were needed.')

    issues = _collect_issues(root, rules=rules)
    if report_path is not None:
        payload = _build_report_payload(root=root, rules=rules, modified=modified, issues=issues)
        _write_report(report_path, payload)
        emit_line(f'Report: {report_path}')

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

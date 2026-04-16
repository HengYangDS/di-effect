"""Guard cross-platform compatibility for core repo workflows."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import re
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_BASH_SHEBANG_REGEX,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_DISALLOWED_ABSOLUTE_PATH_PATTERNS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_DISALLOWED_ENVIRONMENT_REFERENCE_PATTERNS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_DOC_FIX_ENTRIES,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_GITLEAKS_HINTS_REL_PATH,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_GITLEAKS_REQUIRED_TOKENS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_JUSTFILE_REL_PATH,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_JUSTFILE_REQUIRED_TOKENS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_EXACT_PATHS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_PREFIXES,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_PATH_ALLOW_EXACT_PATHS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_PLATFORM_AGNOSTIC_CI_PATTERNS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_POLICY_SOURCE_PATH,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_ROOT_SCAN_GLOBS,
)
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_SCAN_IGNORE_PREFIXES,
)
from di_effect_tooling.repo.cross_platform_compat_policy import CROSS_PLATFORM_COMPAT_SCAN_SUFFIXES
from di_effect_tooling.repo.cross_platform_compat_policy import (
    CROSS_PLATFORM_COMPAT_SHEBANG_GUARD_PREFIXES,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_REPORT_PATH = Path(CROSS_PLATFORM_COMPAT_DEFAULT_REPORT_PATH)


def _compile_regex(pattern: str, *, label: str) -> Pattern[str]:
    """Compile one regex pattern with contextual errors."""
    try:
        return re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        raise SystemExit(f'Invalid regex for {label}: {pattern!r} ({exc})') from exc


def _compile_doc_regex(pattern: str, *, label: str) -> Pattern[str]:
    """Compile one doc-fix regex pattern with contextual errors."""
    try:
        return re.compile(pattern)
    except re.error as exc:
        raise SystemExit(f'Invalid regex for {label}: {pattern!r} ({exc})') from exc


def _build_rules(*, config_path: Optional[Path]) -> Dict[str, Any]:
    """Build runtime rules from policy constants."""
    absolute_path_patterns = tuple(
        _compile_doc_regex(pattern, label='paths.disallowed_absolute_path_patterns')
        for pattern in CROSS_PLATFORM_COMPAT_DISALLOWED_ABSOLUTE_PATH_PATTERNS
    )
    disallowed_environment_reference_patterns = tuple(
        _compile_doc_regex(pattern, label='paths.disallowed_environment_reference_patterns')
        for pattern in CROSS_PLATFORM_COMPAT_DISALLOWED_ENVIRONMENT_REFERENCE_PATTERNS
    )
    platform_agnostic_patterns = tuple(
        _compile_regex(pattern, label='content.platform_agnostic_ci_patterns')
        for pattern in CROSS_PLATFORM_COMPAT_PLATFORM_AGNOSTIC_CI_PATTERNS
    )
    doc_fix_patterns = tuple(
        (_compile_doc_regex(pattern, label='doc_fix.pattern'), replacement)
        for pattern, replacement in CROSS_PLATFORM_COMPAT_DOC_FIX_ENTRIES
    )

    return {
        'config_path': config_path,
        'scan_suffixes': CROSS_PLATFORM_COMPAT_SCAN_SUFFIXES,
        'root_scan_globs': CROSS_PLATFORM_COMPAT_ROOT_SCAN_GLOBS,
        'scan_ignore_prefixes': CROSS_PLATFORM_COMPAT_SCAN_IGNORE_PREFIXES,
        'bash_shebang': _compile_doc_regex(
            CROSS_PLATFORM_COMPAT_BASH_SHEBANG_REGEX,
            label='shebang.regex',
        ),
        'shebang_guard_prefixes': CROSS_PLATFORM_COMPAT_SHEBANG_GUARD_PREFIXES,
        'absolute_path_patterns': absolute_path_patterns,
        'disallowed_environment_reference_patterns': disallowed_environment_reference_patterns,
        'absolute_path_allow_exact_paths': CROSS_PLATFORM_COMPAT_PATH_ALLOW_EXACT_PATHS,
        'legacy_literal_fixes': CROSS_PLATFORM_COMPAT_LEGACY_FIX_PAIRS,
        'legacy_allow_prefixes': CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_PREFIXES,
        'legacy_allow_exact_paths': CROSS_PLATFORM_COMPAT_LEGACY_ALLOW_EXACT_PATHS,
        'platform_agnostic_patterns': platform_agnostic_patterns,
        'doc_fix_patterns': doc_fix_patterns,
        'gitleaks_hints_rel_path': CROSS_PLATFORM_COMPAT_GITLEAKS_HINTS_REL_PATH,
        'gitleaks_hint_tokens': CROSS_PLATFORM_COMPAT_GITLEAKS_REQUIRED_TOKENS,
        'justfile_rel_path': CROSS_PLATFORM_COMPAT_JUSTFILE_REL_PATH,
        'justfile_required_tokens': CROSS_PLATFORM_COMPAT_JUSTFILE_REQUIRED_TOKENS,
    }


DEFAULT_RULES = _build_rules(config_path=Path(CROSS_PLATFORM_COMPAT_POLICY_SOURCE_PATH))


def _load_rules(_root: Path) -> Dict[str, Any]:
    """Load rules from resolved policy constants."""
    return DEFAULT_RULES


# ============================================================================
# Helpers
# ============================================================================


def _matches_root_globs(rel_path: str, globs: Sequence[str]) -> bool:
    """Return whether relative path matches any root-scan glob."""
    return any(fnmatch.fnmatchcase(rel_path, pattern) for pattern in globs)


def _iter_scan_paths(
    root: Path,
    *,
    rules: Optional[Dict[str, Any]] = None,
    candidates: Optional[Sequence[Path]] = None,
) -> Iterable[Path]:
    """Iterate text-like files relevant to cross-platform policy."""
    active = rules or DEFAULT_RULES
    if candidates is None:
        scanned = iter_repo_paths_by_suffix(root, suffixes=active['scan_suffixes'])
        scanned.extend(iter_paths_by_root_glob(root, active['root_scan_globs']))
    else:
        scanned = []
        suffixes = tuple(str(suffix).lower() for suffix in active['scan_suffixes'])
        for candidate in candidates:
            try:
                resolved = candidate.resolve()
            except OSError:
                continue
            if not resolved.is_file():
                continue
            try:
                rel = resolved.relative_to(root).as_posix()
            except ValueError:
                continue
            if rel.lower().endswith(suffixes) or _matches_root_globs(
                rel, active['root_scan_globs']
            ):
                scanned.append(resolved)
    seen = set()
    ordered: List[Path] = []
    for path in scanned:
        if path in seen:
            continue
        seen.add(path)
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if any(rel.startswith(prefix) for prefix in active['scan_ignore_prefixes']):
            continue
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
        content, lines = read_text_lines(path, encoding='utf-8')
    except OSError:
        return []

    issues: List[str] = []

    absolute_allow_paths = set(active['absolute_path_allow_exact_paths'])
    if rel_path not in absolute_allow_paths:
        for line_no, line in enumerate(lines, 1):
            for pattern in active['absolute_path_patterns']:
                if pattern.search(line):
                    issues.append(
                        f'{rel_path}:{line_no} contains machine-specific absolute path '
                        '(use placeholders or repo-relative paths)'
                    )
                    break
            else:
                for pattern in active['disallowed_environment_reference_patterns']:
                    if pattern.search(line):
                        issues.append(
                            f'{rel_path}:{line_no} contains environment-specific service '
                            'endpoint or package index reference '
                            '(use placeholders or locally configured values)'
                        )
                        break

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

    legacy_pairs = tuple(active['legacy_literal_fixes'])
    if legacy_pairs and not _is_legacy_reference_allowed(rel_path, rules=active):
        present_pairs = [
            (legacy, replacement) for legacy, replacement in legacy_pairs if legacy in content
        ]
        if present_pairs:
            for line_no, line in enumerate(lines, 1):
                for legacy, replacement in present_pairs:
                    if legacy in line:
                        issues.append(
                            f'{rel_path}:{line_no} references legacy literal "{legacy}" '
                            f'(use "{replacement}")'
                        )

    if rel_path.endswith('.md'):
        patterns = tuple(active['platform_agnostic_patterns'])
        if any(pattern.search(content) for pattern in patterns):
            for line_no, line in enumerate(lines, 1):
                for pattern in patterns:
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


def _collect_issues(
    root: Path,
    *,
    rules: Optional[Dict[str, Any]] = None,
    candidates: Optional[Sequence[Path]] = None,
) -> List[str]:
    """Collect all compatibility issues."""
    active = rules or DEFAULT_RULES
    issues: List[str] = []
    for path in _iter_scan_paths(root, rules=active, candidates=candidates):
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


def _apply_fixes(
    root: Path,
    *,
    rules: Optional[Dict[str, Any]] = None,
    candidates: Optional[Sequence[Path]] = None,
) -> List[str]:
    """Apply safe fixes and return modified relative paths."""
    active = rules or DEFAULT_RULES
    modified: List[str] = []
    for path in _iter_scan_paths(root, rules=active, candidates=candidates):
        try:
            rel_path = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if _is_legacy_reference_allowed(rel_path, rules=active):
            continue
        try:
            original = read_text(path, encoding='utf-8')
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
    write_json_document(
        report_path,
        payload,
        ensure_ascii=True,
        indent=2,
        encoding='utf-8',
        newline='\n',
    )


def _resolve_input_path(root: Path, raw: str) -> Optional[Path]:
    """Resolve one raw path input to an absolute path."""
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        return candidate.resolve()
    except OSError:
        return None


def _render_repo_relative_path(root: Path, path: Path) -> str:
    """Render one path relative to the repo root when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _render_file_count(count: int) -> str:
    """Render one human-facing file count."""
    if count == 1:
        return '1 file'
    return '{0} files'.format(count)


def _render_summary_rows(
    *,
    apply_fixes: bool,
    modified: Sequence[str],
    report_label: Optional[str],
) -> List[tuple]:
    """Build summary rows for a governed screen report."""
    rows: List[tuple] = []
    if apply_fixes:
        rows.append(('Applied fixes', len(modified)))
    if report_label is not None:
        rows.append(('Report', report_label))
    return rows


def _render_success_detail(
    *,
    apply_fixes: bool,
    modified: Sequence[str],
    report_label: Optional[str],
) -> Optional[str]:
    """Render one compact success detail string."""
    details: List[str] = []
    if apply_fixes:
        if modified:
            details.append('applied safe fixes to {0}'.format(_render_file_count(len(modified))))
        else:
            details.append('no safe fixes were needed')
    if report_label is not None:
        details.append('report written to {0}'.format(report_label))
    if not details:
        return None
    return '; '.join(details)


def _resolve_scan_candidates(root: Path, args: SimpleNamespace) -> Optional[List[Path]]:
    """Resolve optional scan candidates from explicit paths or git diff scope."""
    if args.paths:
        resolved = [_resolve_input_path(root, raw) for raw in args.paths]
        return [path for path in resolved if path is not None]
    if not args.changed_only:
        return None
    changed = git_changed_files(
        root,
        args.base,
        args.head,
        include_untracked=False,
    )
    if changed is None:
        emit_check_notice(
            'Cross-platform compatibility',
            notice='unable to resolve git changed files; falling back to full scan',
        )
        return None
    resolved = [_resolve_input_path(root, rel) for rel in changed]
    return [path for path in resolved if path is not None]


def _parse_args(argv: Sequence[str]) -> SimpleNamespace:
    """Parse CLI args."""
    args = SimpleNamespace(
        apply_fixes=False,
        report_path=None,
        changed_only=False,
        base=None,
        head=None,
        paths=[],
    )
    idx = 0
    while idx < len(argv):
        arg = argv[idx]
        if arg == '--fix':
            args.apply_fixes = True
            idx += 1
            continue
        if arg == '--report-path':
            if idx + 1 >= len(argv):
                raise SystemExit('--report-path requires a value')
            args.report_path = argv[idx + 1]
            idx += 2
            continue
        if arg == '--changed-only':
            args.changed_only = True
            idx += 1
            continue
        if arg in {'--base', '--head'}:
            if idx + 1 >= len(argv):
                raise SystemExit(f'{arg} requires a value')
            value = argv[idx + 1]
            if arg == '--base':
                args.base = value
            else:
                args.head = value
            idx += 2
            continue
        if arg.startswith('-'):
            raise SystemExit(f'Unsupported argument: {arg}')
        args.paths.append(arg)
        idx += 1
        continue
    return args


def _run(args: SimpleNamespace, *, root: Path, rules: Dict[str, Any]) -> int:
    """Execute the cross-platform compatibility check."""
    candidates = _resolve_scan_candidates(root, args)
    report_path = _resolve_report_path(args.report_path, root)
    modified: List[str] = []

    if args.apply_fixes:
        modified = _apply_fixes(root, rules=rules, candidates=candidates)

    issues = _collect_issues(root, rules=rules, candidates=candidates)
    report_label = None
    if report_path is not None:
        payload = _build_report_payload(root=root, rules=rules, modified=modified, issues=issues)
        _write_report(report_path, payload)
        report_label = _render_repo_relative_path(root, report_path)

    if issues:
        emit_check_failure_report(
            'Cross-platform compatibility',
            rows=_render_summary_rows(
                apply_fixes=args.apply_fixes,
                modified=modified,
                report_label=report_label,
            ),
            issues=issues,
            hint='run with --fix to apply known-safe replacements for common drift patterns',
        )
        return 1

    emit_check_success(
        'Cross-platform compatibility',
        detail=_render_success_detail(
            apply_fixes=args.apply_fixes,
            modified=modified,
            report_label=report_label,
        ),
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] = ()) -> int:
    """CLI entrypoint."""
    try:
        parsed = _parse_args(list(argv) if argv else list(sys.argv[1:]))
        root = repo_root()
        rules = _load_rules(root)
        return _run(parsed, root=root, rules=rules)
    except SystemExit as exc:
        reason = str(exc).strip() or 'invalid arguments'
        emit_check_error('Cross-platform compatibility', reason=reason)
        return 2
    except Exception as exc:  # pragma: no cover - defensive runtime path
        emit_check_error('Cross-platform compatibility', reason=str(exc))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

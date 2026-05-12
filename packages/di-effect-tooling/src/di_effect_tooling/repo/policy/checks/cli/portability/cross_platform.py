"""Cross-platform portability CLI.

Responsibility: guard cross-platform portability for core repo workflows.
Usage: invoke via `di-effect repo check portability cross-platform`.
Boundary: CLI surface only; policy loading and scan logic stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence

import di_effect_tooling.repo.python_portability.cross_platform as cross_platform_policy
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import read_text_lines
from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.paths.resolution import resolve_repo_input_path
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import write_json_document_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Bootstrap
# ============================================================================

if cross_platform_policy.DEFAULTS is None:
    raise RuntimeError('Cross-platform portability defaults failed to load.')

# ============================================================================
# Types and Constants
# ============================================================================

CROSS_PLATFORM_DEFAULTS = cross_platform_policy.DEFAULTS
DEFAULT_REPORT_PATH = Path(CROSS_PLATFORM_DEFAULTS.default_report_path)
DEFAULT_COMMAND = build_command_plane_tool_text('repo.check.portability.cross-platform')
_FLAG_OPTIONS = {'--fix': ('apply_fixes', True)}
_VALUE_OPTIONS = {'--report-path': 'report_path'}

# ============================================================================
# Private Helpers
# ============================================================================


def _write_report(report_path: Path, payload: Dict[str, Any]) -> None:
    write_json_document_path(
        report_path,
        payload,
        ensure_ascii=True,
        indent=2,
        encoding='utf-8',
        newline='\n',
    )


def _compile_regex(pattern: str, *, label: str) -> Pattern[str]:
    try:
        return re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        raise SystemExit(f'Invalid regex for {label}: {pattern!r} ({exc})') from exc


def _compile_doc_regex(pattern: str, *, label: str) -> Pattern[str]:
    try:
        return re.compile(pattern)
    except re.error as exc:
        raise SystemExit(f'Invalid regex for {label}: {pattern!r} ({exc})') from exc


def _build_rules(*, config_path: Optional[Path]) -> Dict[str, Any]:
    absolute_path_patterns = tuple(
        _compile_doc_regex(pattern, label='paths.disallowed_absolute_path_patterns')
        for pattern in CROSS_PLATFORM_DEFAULTS.disallowed_absolute_path_patterns
    )
    disallowed_environment_reference_patterns = tuple(
        _compile_doc_regex(pattern, label='paths.disallowed_environment_reference_patterns')
        for pattern in CROSS_PLATFORM_DEFAULTS.disallowed_environment_reference_patterns
    )
    platform_agnostic_patterns = tuple(
        _compile_regex(pattern, label='content.platform_agnostic_ci_patterns')
        for pattern in CROSS_PLATFORM_DEFAULTS.platform_agnostic_ci_patterns
    )
    doc_fix_patterns = tuple(
        (_compile_doc_regex(pattern, label='doc_fix.pattern'), replacement)
        for pattern, replacement in CROSS_PLATFORM_DEFAULTS.doc_fix_entries
    )

    return {
        'config_path': config_path,
        'scan_suffixes': CROSS_PLATFORM_DEFAULTS.scan_suffixes,
        'root_scan_globs': CROSS_PLATFORM_DEFAULTS.root_scan_globs,
        'scan_ignore_prefixes': CROSS_PLATFORM_DEFAULTS.scan_ignore_prefixes,
        'bash_shebang': _compile_doc_regex(
            CROSS_PLATFORM_DEFAULTS.bash_shebang_regex,
            label='shebang.regex',
        ),
        'shebang_guard_prefixes': CROSS_PLATFORM_DEFAULTS.shebang_guard_prefixes,
        'absolute_path_patterns': absolute_path_patterns,
        'disallowed_environment_reference_patterns': disallowed_environment_reference_patterns,
        'absolute_path_allow_exact_paths': CROSS_PLATFORM_DEFAULTS.path_allow_exact_paths,
        'retired_literal_fixes': CROSS_PLATFORM_DEFAULTS.retired_literal_fix_pairs,
        'retired_literal_allow_prefixes': CROSS_PLATFORM_DEFAULTS.retired_literal_allow_prefixes,
        'retired_literal_allow_exact_paths': (
            CROSS_PLATFORM_DEFAULTS.retired_literal_allow_exact_paths
        ),
        'platform_agnostic_patterns': platform_agnostic_patterns,
        'doc_fix_patterns': doc_fix_patterns,
        'gitleaks_hints_rel_path': CROSS_PLATFORM_DEFAULTS.gitleaks_hints_rel_path,
        'gitleaks_hint_tokens': CROSS_PLATFORM_DEFAULTS.gitleaks_required_tokens,
        'justfile_rel_path': CROSS_PLATFORM_DEFAULTS.justfile_rel_path,
        'justfile_required_tokens': CROSS_PLATFORM_DEFAULTS.justfile_required_tokens,
    }


def _load_rules(_root: Path) -> Dict[str, Any]:
    return DEFAULT_RULES


def _iter_scan_paths(  # noqa: C901
    root: Path,
    *,
    rules: Optional[Dict[str, Any]] = None,
    candidates: Optional[Sequence[Path]] = None,
) -> Iterable[Path]:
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
            if rel.lower().endswith(suffixes) or matches_any_path_glob(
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


def _is_retired_literal_allowed(rel_path: str, *, rules: Optional[Dict[str, Any]] = None) -> bool:
    active = rules or DEFAULT_RULES
    if rel_path in active['retired_literal_allow_exact_paths']:
        return True
    return any(rel_path.startswith(prefix) for prefix in active['retired_literal_allow_prefixes'])


def _collect_file_issues(  # noqa: C901, PLR0912
    path: Path,
    root: Path,
    *,
    rules: Optional[Dict[str, Any]] = None,
) -> List[str]:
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
            f'{rel_path}:1 shell entrypoint template is not allowed; use a Python entrypoint template'
        )

    if rel_path.startswith(active['shebang_guard_prefixes']):
        first_line = lines[0] if lines else ''
        if active['bash_shebang'].search(first_line):
            issues.append(
                f'{rel_path}:1 bash/shebang script detected in a cross-platform guarded path'
            )

    retired_pairs = tuple(active['retired_literal_fixes'])
    if retired_pairs and not _is_retired_literal_allowed(rel_path, rules=active):
        present_pairs = [
            (retired, replacement) for retired, replacement in retired_pairs if retired in content
        ]
        if present_pairs:
            for line_no, line in enumerate(lines, 1):
                for retired, replacement in present_pairs:
                    if retired in line:
                        issues.append(
                            f'{rel_path}:{line_no} references retired literal "{retired}" '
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
    active = rules or DEFAULT_RULES
    issues: List[str] = []
    for path in _iter_scan_paths(root, rules=active, candidates=candidates):
        issues.extend(_collect_file_issues(path, root, rules=active))
    return issues


def _apply_safe_fixes(content: str, *, rules: Optional[Dict[str, Any]] = None) -> tuple:
    active = rules or DEFAULT_RULES
    updated = content
    replacements = 0
    for old, new in active['retired_literal_fixes']:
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
    active = rules or DEFAULT_RULES
    modified: List[str] = []
    for path in _iter_scan_paths(root, rules=active, candidates=candidates):
        try:
            rel_path = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if _is_retired_literal_allowed(rel_path, rules=active):
            continue
        try:
            original = read_text(path, encoding='utf-8')
        except OSError:
            continue
        updated, replacements = _apply_safe_fixes(original, rules=active)
        if replacements <= 0 or updated == original:
            continue
        write_text_path(path, updated, encoding='utf-8', newline='\n')
        modified.append(rel_path)
    return modified


def _resolve_report_path(raw: Optional[str], root: Path) -> Optional[Path]:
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
        'timestamp_utc': utc_now_iso(),
        'ok': len(issues) == 0,
        'issues': list(issues),
        'issue_count': len(issues),
        'applied_fixes': list(modified),
        'applied_fix_count': len(modified),
        'config_path': config_rel,
    }


def _render_file_count(count: int) -> str:
    if count == 1:
        return '1 file'
    return f'{count} files'


def _render_summary_rows(
    *,
    apply_fixes: bool,
    modified: Sequence[str],
    report_label: Optional[str],
) -> List[tuple]:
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
    details: List[str] = []
    if apply_fixes:
        if modified:
            details.append(f'applied safe fixes to {_render_file_count(len(modified))}')
        else:
            details.append('no safe fixes were needed')
    if report_label is not None:
        details.append(f'report written to {report_label}')
    if not details:
        return None
    return '; '.join(details)


def _resolve_scan_candidates(root: Path, args: ChangedScopeCliArgs) -> Optional[List[Path]]:
    if args.paths:
        resolved = [resolve_repo_input_path(root, raw) for raw in args.paths]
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
            'Cross-platform portability',
            notice='unable to resolve git changed files; falling back to full scan',
        )
        return None
    resolved = [resolve_repo_input_path(root, rel) for rel in changed]
    return [path for path in resolved if path is not None]


def _run(args: ChangedScopeCliArgs, *, root: Path, rules: Dict[str, Any]) -> int:
    candidates = _resolve_scan_candidates(root, args)
    apply_fixes = bool(_arg_value(args, 'apply_fixes', False))
    report_path = _resolve_report_path(_optional_arg_text(args, 'report_path'), root)
    modified: List[str] = []

    if apply_fixes:
        modified = _apply_fixes(root, rules=rules, candidates=candidates)

    issues = _collect_issues(root, rules=rules, candidates=candidates)
    report_label = None
    if report_path is not None:
        payload = _build_report_payload(root=root, rules=rules, modified=modified, issues=issues)
        _write_report(report_path, payload)
        report_label = format_path(report_path, root)

    return emit_issue_check_outcome(
        'Cross-platform portability',
        rows=_render_summary_rows(
            apply_fixes=apply_fixes,
            modified=modified,
            report_label=report_label,
        ),
        issues=issues,
        hint='run with --fix to apply known-safe replacements for common drift patterns',
        success_detail=_render_success_detail(
            apply_fixes=apply_fixes,
            modified=modified,
            report_label=report_label,
        ),
    )


def _arg_value(args: object, name: str, default: object) -> object:
    values = getattr(args, 'values', None)
    if isinstance(values, dict):
        return values.get(name, default)
    return getattr(args, name, default)


def _optional_arg_text(args: object, name: str) -> Optional[str]:
    raw = _arg_value(args, name, None)
    if raw is None:
        return None
    return str(raw)


def _run_with_repo_rules(args: ChangedScopeCliArgs) -> int:
    root = repo_root()
    return _run(args, root=root, rules=_load_rules(root))


# ============================================================================
# Module State
# ============================================================================

DEFAULT_RULES = _build_rules(config_path=Path(CROSS_PLATFORM_DEFAULTS.policy_source_path))
main = changed_scope_check_main(
    'Cross-platform portability',
    usage=(
        f'{DEFAULT_COMMAND} [--fix] [--report-path PATH] [--changed-only] '
        '[--base REF] [--head REF] [PATH ...]'
    ),
    description='Guard cross-platform portability for core repo workflows.',
    run_check=_run_with_repo_rules,
    flag_options=_FLAG_OPTIONS,
    value_options=_VALUE_OPTIONS,
    defaults={
        'apply_fixes': False,
        'report_path': None,
        'changed_only': False,
        'base': None,
        'head': None,
    },
    missing_value_message='{option} requires a value',
    unsupported_option_message='Unsupported argument: {option}',
)

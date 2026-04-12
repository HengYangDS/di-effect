#!/usr/bin/env python
"""Generate a migration backlog for format selection violations."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.config.loaders.files import parse_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.format.checks import collect_json_allowlist_violations
from di_effect_tooling.format.checks import collect_json_violations
from di_effect_tooling.format.policy import is_lock_path
from di_effect_tooling.format.policy import is_schema_path
from di_effect_tooling.format.policy import is_test_path
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-migration-audit.json'
DEFAULT_OUTPUT_MD = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-migration-audit.md'

_PRIORITY_PREFIXES: Tuple[Tuple[str, int], ...] = (
    ('packages/', 1),
    ('resources/', 2),
    ('rules/', 3),
    ('.config/', 3),
    ('.github/', 3),
    ('tools/', 4),
    ('examples/', 5),
    ('docs/', 6),
)

_TOOL_PREFIXES = ('.config/', '.github/', 'tools/', 'rules/')
_CODEOWNERS_CANDIDATES = (
    'CODEOWNERS',
    '.github/CODEOWNERS',
    'docs/CODEOWNERS',
    'docs/CODEOWNERS',
)
_OWNERS_REGISTRY_PATH = Path('.config/tooling/repo/owners.toml')
_MIN_CODEOWNERS_COLUMNS = 2

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate format migration backlog.', add_completion=False)

_OUTPUT_OPTION = typer.Option(DEFAULT_OUTPUT, '--output', help='Output JSON report path.')
_OUTPUT_MD_OPTION = typer.Option(
    DEFAULT_OUTPUT_MD,
    '--output-md',
    help='Output Markdown report path (use "-" to skip).',
)
_CHECK_OPTION = typer.Option(False, '--check', help='Check without writing output.')
_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Limit report to repo-relative paths (repeatable).',
)
_OWNER_OPTION = typer.Option(
    None,
    '--owner',
    help='Limit report to owner mapping IDs (repeatable).',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = _OUTPUT_OPTION,
    output_md: str = _OUTPUT_MD_OPTION,
    check: bool = _CHECK_OPTION,
    paths: Optional[List[str]] = _PATH_OPTION,
    owners: Optional[List[str]] = _OWNER_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the format migration audit."""
    args = prepare_cli_args(
        ctx,
        output=output,
        output_md=output_md,
        check=check,
        paths=paths or [],
        owners=owners or [],
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    return _run(args, root=root)


# ============================================================================
# Helpers
# ============================================================================


def _priority_for(path: str) -> int:
    """Return priority for a candidate path."""
    for prefix, priority in _PRIORITY_PREFIXES:
        if path.startswith(prefix):
            return priority
    return 9


def _normalize_path_filter(value: str, root: Path) -> str:
    """Normalize a path filter to repo-relative form."""
    candidate = resolve_repo_path(root, value)
    try:
        return candidate.relative_to(root).as_posix().lstrip('./')
    except ValueError:
        return candidate.as_posix()


def _normalize_path_filters(values: Sequence[str], root: Path) -> List[str]:
    """Normalize and de-duplicate path filters."""
    seen = set()
    normalized: List[str] = []
    for value in values:
        cleaned = value.strip()
        if not cleaned:
            continue
        rel = _normalize_path_filter(cleaned, root)
        if rel in seen:
            continue
        seen.add(rel)
        normalized.append(rel)
    return normalized


def _normalize_owner_filters(values: Sequence[str]) -> List[str]:
    """Normalize and de-duplicate owner filters."""
    seen = set()
    normalized: List[str] = []
    for value in values:
        cleaned = value.strip()
        if not cleaned:
            continue
        if cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
    return normalized


def _matches_path_filters(rel: str, filters: Sequence[str]) -> bool:
    """Return True when a path matches any filter."""
    if not filters:
        return True
    for entry in filters:
        prefix = entry.rstrip('/')
        if rel == prefix or rel.startswith(f'{prefix}/'):
            return True
    return False


def _resolve_codeowners_path(root: Path) -> Optional[Path]:
    """Resolve the first CODEOWNERS file available."""
    for candidate in _CODEOWNERS_CANDIDATES:
        path = (root / candidate).resolve()
        if path.exists():
            return path
    return None


def _load_owner_registry(path: Path) -> Tuple[List[Tuple[str, List[str]]], List[str]]:
    """Load owner mapping entries from a TOML registry."""
    issues: List[str] = []
    entries: List[Tuple[str, List[str]]] = []
    try:
        payload = load_toml_mapping(path)
    except Exception as exc:
        return entries, [f'Failed to parse owner registry {path.as_posix()}: {exc}']

    raw_rules = payload.get('rules')
    if not isinstance(raw_rules, list):
        return entries, ['Owner registry must define [[rules]] entries.']

    for index, rule in enumerate(raw_rules, start=1):
        if not isinstance(rule, dict):
            issues.append(f'Owner registry rule #{index} must be a table.')
            continue
        pattern = str(rule.get('pattern', '')).strip()
        raw_owners = rule.get('owners')
        if not pattern:
            issues.append(f'Owner registry rule #{index} has empty pattern.')
            continue
        if not isinstance(raw_owners, list):
            issues.append(f'Owner registry rule #{index} must define owners as an array.')
            continue
        owners = [str(owner).strip() for owner in raw_owners if str(owner).strip()]
        if not owners:
            issues.append(f'Owner registry rule #{index} has no valid owners.')
            continue
        entries.append((pattern, owners))
    return entries, issues


def _resolve_owner_entries(
    root: Path,
) -> Tuple[List[Tuple[str, List[str]]], Optional[str], List[str]]:
    """Resolve owner mapping entries from registry first, then CODEOWNERS."""
    issues: List[str] = []
    registry_path = root / _OWNERS_REGISTRY_PATH
    if registry_path.exists():
        entries, parse_issues = _load_owner_registry(registry_path)
        issues.extend(parse_issues)
        if entries:
            return entries, format_path(registry_path, root), issues

    codeowners_path = _resolve_codeowners_path(root)
    if codeowners_path:
        entries = _load_codeowners(codeowners_path)
        return entries, format_path(codeowners_path, root), issues
    return [], None, issues


def _load_codeowners(path: Path) -> List[Tuple[str, List[str]]]:
    """Load CODEOWNERS entries from a file."""
    entries: List[Tuple[str, List[str]]] = []
    for line in read_lines(path, encoding='utf-8'):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        parts = stripped.split()
        if len(parts) < _MIN_CODEOWNERS_COLUMNS:
            continue
        pattern = parts[0]
        owners = parts[1:]
        entries.append((pattern, owners))
    return entries


def _match_codeowners(pattern: str, rel: str) -> bool:
    """Return True when a CODEOWNERS pattern matches."""
    candidate = rel.lstrip('/')
    normalized = pattern.strip()
    if normalized.startswith('/'):
        normalized = normalized[1:]
    if normalized.endswith('/'):
        normalized = normalized.rstrip('/') + '/**'
    return fnmatch.fnmatch(candidate, normalized)


def _resolve_owners(rel: str, entries: Sequence[Tuple[str, List[str]]]) -> List[str]:
    """Resolve owners for a path from CODEOWNERS entries."""
    matched: List[str] = []
    for pattern, owners in entries:
        if _match_codeowners(pattern, rel):
            matched = owners
    return matched


def _classify_candidate(path: str) -> Dict[str, object]:
    """Classify a JSON candidate and recommend a migration action."""
    action = 'migrate_to_toml'
    recommended = 'toml'
    rationale = 'Human-authored config default.'
    if is_test_path(path):
        action = 'allowlist_json'
        recommended = 'json'
        rationale = 'Test artifacts should remain JSON.'
    elif is_schema_path(path):
        action = 'allowlist_json'
        recommended = 'json'
        rationale = 'Schema artifacts should remain JSON.'
    elif is_lock_path(path):
        action = 'allowlist_json'
        recommended = 'json'
        rationale = 'Lock artifacts should remain JSON.'
    elif path.startswith(_TOOL_PREFIXES):
        action = 'tool_bound_review'
        recommended = 'tool-mandated'
        rationale = 'Tool-bound config: confirm tool format or relocate.'
    return {
        'priority': _priority_for(path),
        'action': action,
        'recommended_format': recommended,
        'rationale': rationale,
    }


def _build_report(
    root: Path,
    *,
    path_filters: Sequence[str],
    owner_filters: Sequence[str],
    owner_entries: Sequence[Tuple[str, List[str]]],
    owners_source: Optional[str],
    owner_source_issues: Sequence[str],
) -> Dict[str, object]:
    """Build the format migration audit report."""
    allowlist_violations = collect_json_allowlist_violations(root)
    disallowed = collect_json_violations(root)
    normalized_paths = _normalize_path_filters(path_filters, root)
    normalized_owners = _normalize_owner_filters(owner_filters)
    candidates: List[Dict[str, object]] = []
    for path in sorted(set(allowlist_violations)):
        if not _matches_path_filters(path, normalized_paths):
            continue
        owners = _resolve_owners(path, owner_entries) if owner_entries else []
        if normalized_owners and not (set(owners) & set(normalized_owners)):
            continue
        entry = {'path': path, 'status': 'allowlist_violation', 'owners': owners}
        entry.update(_classify_candidate(path))
        candidates.append(entry)

    for path, reason in sorted(disallowed):
        if not _matches_path_filters(path, normalized_paths):
            continue
        owners = _resolve_owners(path, owner_entries) if owner_entries else []
        if normalized_owners and not (set(owners) & set(normalized_owners)):
            continue
        entry = {
            'path': path,
            'status': 'disallowed_json',
            'policy_reason': reason,
            'owners': owners,
        }
        entry.update(_classify_candidate(path))
        candidates.append(entry)

    counts_by_action: Dict[str, int] = {}
    counts_by_status: Dict[str, int] = {}
    counts_by_owner: Dict[str, int] = {}
    for entry in candidates:
        action = entry.get('action', 'unknown')
        status = entry.get('status', 'unknown')
        counts_by_action[action] = counts_by_action.get(action, 0) + 1
        counts_by_status[status] = counts_by_status.get(status, 0) + 1
        owners = entry.get('owners') or []
        if not owners:
            counts_by_owner['unowned'] = counts_by_owner.get('unowned', 0) + 1
            continue
        for owner in owners:
            counts_by_owner[owner] = counts_by_owner.get(owner, 0) + 1

    candidates_sorted = sorted(candidates, key=lambda item: (item['priority'], item['path']))

    return {
        'generated_at': utc_now(),
        'root': str(root),
        'filters': {
            'paths': normalized_paths,
            'owners': normalized_owners,
        },
        'owners_source': owners_source,
        'owners_source_issues': list(owner_source_issues),
        'total_candidates': len(candidates_sorted),
        'counts_by_action': counts_by_action,
        'counts_by_status': counts_by_status,
        'counts_by_owner': counts_by_owner,
        'candidates': candidates_sorted,
    }


def _format_markdown(report: Dict[str, object]) -> str:
    """Render the audit report as Markdown."""
    filters = report.get('filters') if isinstance(report.get('filters'), dict) else {}
    path_filters = filters.get('paths') if isinstance(filters.get('paths'), list) else []
    owner_filters = filters.get('owners') if isinstance(filters.get('owners'), list) else []
    filter_lines = []
    if path_filters:
        filter_lines.append('paths={0}'.format(', '.join(path_filters)))
    if owner_filters:
        filter_lines.append('owners={0}'.format(', '.join(owner_filters)))
    filter_label = 'None' if not filter_lines else '; '.join(filter_lines)
    lines = [
        '# Format Migration Backlog',
        '',
        f'Generated: {report.get("generated_at", "")}',
        f'Filters: {filter_label}',
        '',
        '| Priority | Path | Owners | Status | Action | Recommended | Rationale |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    for entry in report.get('candidates', []):
        owners = entry.get('owners') or []
        owner_label = ', '.join(owners) if owners else '-'
        lines.append(
            '| {0} | `{1}` | {2} | {3} | {4} | {5} | {6} |'.format(
                entry.get('priority', ''),
                entry.get('path', ''),
                owner_label,
                entry.get('status', ''),
                entry.get('action', ''),
                entry.get('recommended_format', ''),
                entry.get('rationale', ''),
            )
        )
    return '\n'.join(lines) + '\n'


def _write_report(
    report: Dict[str, object],
    output: Path,
    output_md: str,
    *,
    check: bool,
    root: Path,
) -> int:
    """Write or check the audit report outputs."""
    output = ensure_output_file(output)
    content = dump_json_document(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output.exists():
            emit_line(f'Missing migration report at {format_path(output, root)}.')
            return 1
        current = read_text(output, encoding='utf-8')
        report_payload = dict(report)
        try:
            current_payload = parse_json_mapping(current)
        except (TypeError, ValueError):
            current_payload = None
        if isinstance(current_payload, dict) and 'generated_at' in current_payload:
            report_payload['generated_at'] = current_payload.get('generated_at')
        content = dump_json_document(report_payload, indent=2, sort_keys=True) + '\n'
        if current != content:
            emit_line('Format migration audit is out of date.')
            return 1
        emit_line('Format migration audit is up to date.')
        return 0
    write_json_document(output, report, indent=2, sort_keys=True, encoding='utf-8', newline='\n')
    emit_line(f'Format migration audit: {format_path(output, root)}')

    if output_md and output_md != '-':
        md_path = ensure_output_file(Path(output_md))
        md_content = _format_markdown(report)
        write_text(md_path, md_content, encoding='utf-8', newline='\n')
        emit_line(f'Format migration audit (md): {format_path(md_path, root)}')
    return 0


def _run(args, *, root: Path) -> int:
    """Execute the audit workflow."""
    owner_entries, owners_source, owner_source_issues = _resolve_owner_entries(root)
    owners_filter = _normalize_owner_filters(args.owners)
    if owners_filter and not owner_entries:
        emit_line(
            'Owner mapping unavailable; configure .config/tooling/repo/owners.toml or CODEOWNERS.',
            file=sys.stderr,
        )
        return 2
    report = _build_report(
        root,
        path_filters=args.paths,
        owner_filters=owners_filter,
        owner_entries=owner_entries,
        owners_source=owners_source,
        owner_source_issues=owner_source_issues,
    )
    return _write_report(
        report,
        args.output,
        args.output_md,
        check=args.check,
        root=root,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

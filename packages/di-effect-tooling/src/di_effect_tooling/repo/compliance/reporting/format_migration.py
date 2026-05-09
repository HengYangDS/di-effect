"""Format-migration audit runtime and CLI.

Responsibility: expose the canonical format-migration backlog surface and build its report
artifacts.
Usage: invoke via ``di-effect repo governance report format-migration`` or
import the report helpers for focused tests and package workflows.
Boundary: format-migration reporting plus CLI binding only; no sibling runtime shim.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.compliance.reporting.format_migration_cache as format_migration_cache
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.cache import FingerprintCacheState
from di_effect_tooling.cli.runtime_support.cache import cache_entry_matches_fingerprint
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.format.policy.checks import collect_json_allowlist_violations
from di_effect_tooling.format.policy.checks import collect_json_violations
from di_effect_tooling.format.policy.paths import is_lock_path
from di_effect_tooling.format.policy.paths import is_schema_path
from di_effect_tooling.format.policy.paths import is_test_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.ownership.mapping import OWNER_MAPPING_POLICY_PATH
from di_effect_tooling.repo.runtime.ownership.mapping import resolve_owner_entries
from di_effect_tooling.repo.runtime.ownership.mapping import resolve_owners
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_REL = format_migration_cache.DEFAULT_OUTPUT_REL
DEFAULT_OUTPUT_MD_REL = format_migration_cache.DEFAULT_OUTPUT_MD_REL
DEFAULT_OUTPUT = DEFAULT_OUTPUT_REL
DEFAULT_OUTPUT_MD = format_migration_cache.DEFAULT_OUTPUT_MD
OWNER_MAPPING_UNAVAILABLE_MESSAGE = (
    f'Owner mapping unavailable; configure {OWNER_MAPPING_POLICY_PATH.as_posix()} or CODEOWNERS.'
)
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

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate format-migration backlog reports for JSON policy violations.',
    add_completion=False,
)

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output JSON report path.',
)

OUTPUT_MD_OPTION = typer.Option(
    DEFAULT_OUTPUT_MD,
    '--output-md',
    help='Output Markdown report path (use "-" to skip).',
)

CHECK_OPTION = check_option(
    help_text='Check without writing output.',
)

PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Limit report to repo-relative paths (repeatable).',
)

OWNER_OPTION = typer.Option(
    None,
    '--owner',
    help='Limit report to owner mapping IDs (repeatable).',
)


@app.command('run')
def command(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    output_md: str = OUTPUT_MD_OPTION,
    check: bool = CHECK_OPTION,
    paths: Optional[List[str]] = PATH_OPTION,
    owners: Optional[List[str]] = OWNER_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate or verify the format-migration backlog."""
    return run_local_prepared_command(
        locals(),
        overrides={
            'paths': paths or [],
            'owners': owners or [],
        },
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(
    args: DynamicValue,
    *,
    root: Optional[Path] = None,
    emit: Callable[..., None] = emit_line,
) -> int:
    """Execute the package-owned format-migration workflow for one prepared argument object."""
    base_root = root or repo_root()
    owner_entries, owners_source, owner_source_issues = resolve_owner_entries(base_root)
    owner_filters = normalize_owner_filters(string_sequence(args.owners))
    if owner_filters and not owner_entries:
        emit(OWNER_MAPPING_UNAVAILABLE_MESSAGE, file=sys.stderr)
        return 2
    path_filters = string_sequence(args.paths)
    output_path = Path(args.output)
    output_md = str(args.output_md)

    def _run_miss(_cache_state: FingerprintCacheState) -> int:
        report = build_format_migration_report(
            base_root,
            path_filters=path_filters,
            owner_filters=owner_filters,
            owner_entries=owner_entries,
            owners_source=owners_source,
            owner_source_issues=owner_source_issues,
        )
        return write_format_migration_report(
            report,
            output_path,
            output_md,
            check=bool(getattr(args, 'check', False)),
            root=base_root,
            emit=emit,
        )

    return run_fingerprint_check(
        title='Format migration audit',
        root=base_root,
        cache_env=format_migration_cache.CACHE_ENV,
        cache_path_env=format_migration_cache.CACHE_PATH_ENV,
        default_path=format_migration_cache.DEFAULT_CACHE_PATH,
        cache_version=format_migration_cache.CACHE_VERSION,
        cache_key=format_migration_cache.CACHE_KEY,
        fingerprint_provider=lambda: format_migration_cache.compute_fingerprint(
            base_root,
            path_filters=path_filters,
            owner_filters=owner_filters,
        ),
        run_check=_run_miss,
        cache_hit_predicate=lambda cache_state: _cached_outputs_match(
            cache_state,
            base_root,
            output_path=output_path,
            output_md=output_md,
        ),
        save_extra_provider=lambda _cache_state: _cache_extra(
            base_root,
            output_path=output_path,
            output_md=output_md,
        ),
    )


def normalize_path_filter(value: str, root: Path) -> str:
    """Normalize one path filter to repo-relative form."""
    candidate = resolve_repo_path(root, value)
    try:
        return normalize_repo_path(candidate.relative_to(root).as_posix())
    except ValueError:
        return candidate.as_posix()


def normalize_path_filters(values: Sequence[str], root: Path) -> List[str]:
    """Normalize and de-duplicate repo-relative path filters."""
    seen = set()
    normalized: List[str] = []
    for value in values:
        cleaned = value.strip()
        if not cleaned:
            continue
        rel = normalize_path_filter(cleaned, root)
        if rel in seen:
            continue
        seen.add(rel)
        normalized.append(rel)
    return normalized


def normalize_owner_filters(values: Sequence[str]) -> List[str]:
    """Normalize and de-duplicate owner filters."""
    seen = set()
    normalized: List[str] = []
    for value in values:
        cleaned = value.strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
    return normalized


def build_format_migration_report(
    root: Path,
    *,
    path_filters: Sequence[str],
    owner_filters: Sequence[str],
    owner_entries: Sequence[Tuple[str, Sequence[str]]],
    owners_source: Optional[str],
    owner_source_issues: Sequence[str],
) -> Dict[str, object]:
    """Build one format-migration audit report payload."""
    allowlist_violations = collect_json_allowlist_violations(root)
    disallowed = collect_json_violations(root)
    normalized_paths = normalize_path_filters(path_filters, root)
    normalized_owners = normalize_owner_filters(owner_filters)
    candidates: List[Dict[str, object]] = []
    for path in sorted(set(allowlist_violations)):
        if not _matches_path_filters(path, normalized_paths):
            continue
        owners = resolve_owners(path, owner_entries) if owner_entries else []
        if normalized_owners and not (set(owners) & set(normalized_owners)):
            continue
        entry: Dict[str, object] = {
            'path': path,
            'status': 'allowlist_violation',
            'owners': owners,
        }
        entry.update(_classify_candidate(path))
        candidates.append(entry)

    for path, reason in sorted(disallowed):
        if not _matches_path_filters(path, normalized_paths):
            continue
        owners = resolve_owners(path, owner_entries) if owner_entries else []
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
        action = str(entry.get('action', 'unknown'))
        status = str(entry.get('status', 'unknown'))
        counts_by_action[action] = counts_by_action.get(action, 0) + 1
        counts_by_status[status] = counts_by_status.get(status, 0) + 1
        owners = string_sequence(entry.get('owners'))
        if not owners:
            counts_by_owner['unowned'] = counts_by_owner.get('unowned', 0) + 1
            continue
        for owner in owners:
            owner_key = str(owner)
            counts_by_owner[owner_key] = counts_by_owner.get(owner_key, 0) + 1

    candidates_sorted = sorted(
        candidates,
        key=lambda item: (int_value(item.get('priority'), default=9), str(item.get('path') or '')),
    )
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


def write_format_migration_report(
    report: Dict[str, object],
    output: Path,
    output_md: str,
    *,
    check: bool,
    root: Path,
    emit: Callable[..., None],
) -> int:
    """Write or check one format-migration audit output set."""
    output = ensure_output_file(output)
    content = dump_json_document(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output.exists():
            emit(f'Missing migration report at {format_path(output, root)}.')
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
            emit('Format migration audit is out of date.')
            return 1
        emit('Format migration audit is up to date.')
        return 0

    output = write_json_mapping_path(output, report, encoding='utf-8', newline='\n')
    emit(f'Format migration audit: {format_path(output, root)}')
    if output_md and output_md != '-':
        md_content = _format_markdown(report)
        projection = text_artifact_projection(root, Path(output_md), md_content)
        projection.write()
        md_path = projection.path
        emit(f'Format migration audit (md): {format_path(md_path, root)}')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _cached_outputs_match(
    cache_state: FingerprintCacheState,
    root: Path,
    *,
    output_path: Path,
    output_md: str,
) -> bool:
    if cache_state.entries is None or not cache_state.fingerprint:
        return False
    if not cache_entry_matches_fingerprint(
        cache_state.entries,
        format_migration_cache.CACHE_KEY,
        cache_state.fingerprint,
    ):
        return False
    cached = mapping_or_empty(cache_state.entries.get(format_migration_cache.CACHE_KEY))
    return cached.get('outputs') == format_migration_cache.compute_output_fingerprints(
        root,
        output_path=output_path,
        output_md=output_md,
    )


def _cache_extra(
    root: Path,
    *,
    output_path: Path,
    output_md: str,
) -> Optional[Dict[str, object]]:
    outputs = format_migration_cache.compute_output_fingerprints(
        root,
        output_path=output_path,
        output_md=output_md,
    )
    if outputs is None:
        return None
    extra: Dict[str, object] = {'outputs': outputs}
    repo_state = format_migration_cache.compute_repo_state(root)
    if repo_state is not None:
        extra['repo_state'] = repo_state
    return extra


def _priority_for(path: str) -> int:
    for prefix, priority in _PRIORITY_PREFIXES:
        if path.startswith(prefix):
            return priority
    return 9


def _matches_path_filters(rel: str, filters: Sequence[str]) -> bool:
    if not filters:
        return True
    for entry in filters:
        prefix = entry.rstrip('/')
        if rel == prefix or rel.startswith(f'{prefix}/'):
            return True
    return False


def _classify_candidate(path: str) -> Dict[str, object]:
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


def _format_markdown(report: Dict[str, object]) -> str:
    filters = mapping_or_empty(report.get('filters'))
    path_filters = string_sequence(filters.get('paths'))
    owner_filters = string_sequence(filters.get('owners'))
    filter_lines = []
    if path_filters:
        filter_lines.append('paths={}'.format(', '.join(path_filters)))
    if owner_filters:
        filter_lines.append('owners={}'.format(', '.join(owner_filters)))
    filter_label = 'None' if not filter_lines else '; '.join(filter_lines)
    lines = [
        '# Format Migration Backlog',
        '',
        'Generated: {}'.format(report.get('generated_at', '')),
        f'Filters: {filter_label}',
        '',
        '| Priority | Path | Owners | Status | Action | Recommended | Rationale |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    for entry in mapping_sequence(report.get('candidates')):
        owners = string_sequence(entry.get('owners'))
        owner_label = ', '.join(str(owner) for owner in owners) if owners else '-'
        lines.append(
            '| {} | `{}` | {} | {} | {} | {} | {} |'.format(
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


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

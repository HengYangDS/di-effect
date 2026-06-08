"""Compliance report source collectors.

Responsibility: build the repository compliance-report payload and handle report file state.
Usage: import from command-kernel wrappers or higher-level package runtimes.
Boundary: repository inspection and JSON artifact logic only; evidence lifecycle stays in callers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.format.policy.exceptions as format_policy_exceptions
import di_effect_tooling.format.policy.paths as format_policy_paths
import di_effect_tooling.format.policy.state as format_policy_state
import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals as command_literals_surface
import di_effect_tooling.repo.policy.checks.surfaces.format.template_schema as format_template_schema
from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import file_content_digest
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_token
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.runtime_support.cache import cache_entry_matches_fingerprint
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.format.policy.checks import collect_extension_violations
from di_effect_tooling.format.policy.checks import collect_json_allowlist_violations
from di_effect_tooling.format.policy.checks import collect_json_violations
from di_effect_tooling.format.policy.exceptions import build_format_exception_report
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals import (
    collect_command_literal_check_result,
)
from di_effect_tooling.repo.policy.checks.surfaces.format.template_schema import (
    build_format_template_schema_report,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    iter_cli_command_plane_registry_payload_paths,
)
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT_REL = Path('var/reports/compliance/format-compliance.json')
_COMPLIANCE_REPORT_COMMAND = build_command_plane_tool_text('repo.governance.report.compliance')
CACHE_ENV = 'DI_EFFECT_COMPLIANCE_REPORT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_COMPLIANCE_REPORT_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'compliance-report'
DEFAULT_CACHE_PATH = Path('var/cache/repo/compliance_report.json')

# ============================================================================
# Public API
# ============================================================================


def build_compliance_report(root: Path) -> dict[str, object]:
    """Build the full compliance report payload."""
    return build_report_payload(
        {
            'format_selection': _collect_format_selection(root),
            'format_template_schema': build_format_template_schema_report(root),
            'command_literals': _collect_command_literals(root),
            'resource_registry': collect_resource_registry_status(root),
            'ir_runtime': collect_ir_runtime_status(root),
        },
        mapping_fields=(
            'format_selection',
            'format_template_schema',
            'command_literals',
            'resource_registry',
            'ir_runtime',
        ),
    )


def collect_resource_registry_status(root: Path) -> dict[str, object]:
    """Collect resource-registry status information."""
    registry_path = root / 'resources' / 'registry' / 'resources.json'
    if not registry_path.exists():
        return {'path': format_path(registry_path, root), 'missing': True}
    try:
        payload = mapping_or_empty(load_json_mapping(registry_path))
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
        return {
            'path': format_path(registry_path, root),
            'error': f'failed to read: {exc}',
        }
    resources = payload.get('resources')
    count = len(resources) if isinstance(resources, list) else 0
    return {
        'path': format_path(registry_path, root),
        'generated_at': payload.get('generated_at'),
        'resource_count': count,
    }


def collect_ir_runtime_status(root: Path) -> dict[str, object]:
    """Collect IR runtime/query status details."""
    runtime_path = (
        root / 'packages' / 'di-effect-data' / 'src' / 'di_effect_data' / 'ir' / 'runtime.py'
    )
    query_path = root / 'packages' / 'di-effect-data' / 'src' / 'di_effect_data' / 'ir' / 'query.py'
    runtime_exists = runtime_path.exists()
    query_exists = query_path.exists()
    query_emission = False
    if runtime_exists:
        try:
            content = read_text(runtime_path, encoding='utf-8')
        except OSError:
            content = ''
        query_emission = 'build_query_logical_ir' in content and 'query_logical' in content
    return {
        'runtime_path': format_path(runtime_path, root),
        'query_path': format_path(query_path, root),
        'runtime_exists': runtime_exists,
        'query_module_exists': query_exists,
        'query_logical_emission': query_emission,
    }


def compute_compliance_report_fingerprint(root: Path) -> str | None:
    """Return a fingerprint for compliance-report inputs."""
    command_literals_fingerprint = command_literals_surface.compute_command_literal_fingerprint(
        root,
    )
    if not command_literals_fingerprint:
        return None
    tokens = [f'command_literals:{command_literals_fingerprint}']
    tokens.extend(
        _path_fingerprint_token(root, path)
        for path in _iter_compliance_report_fingerprint_paths(root)
    )
    return digest_tokens(tokens)


def compute_compliance_report_output_fingerprint(
    root: Path,
    output_path: Path = DEFAULT_OUTPUT_REL,
) -> dict[str, str] | None:
    """Return content fingerprints for compliance-report outputs."""
    path = _resolve_output_path(root, output_path)
    digest = file_content_digest(path)
    if digest is None:
        return None
    return {path.as_posix(): digest}


def compute_compliance_report_repo_state(
    root: Path,
    *,
    env: Mapping[str, str] | None = None,
) -> dict[str, str] | None:
    """Return a cheap repo-state summary for compliance-report preflight cache hits."""
    return compliance_report_repo_state_scope(root).compute(root, env=env)


def compliance_report_repo_state_scope(root: Path) -> RepoStateScope:
    """Return the compliance-report repo-state scope."""
    return RepoStateScope(
        path_globs=_compliance_report_repo_state_globs(),
        static_paths=_compliance_report_static_paths(root),
    )


def write_compliance_report(
    report: dict[str, object],
    output_path: Path,
    *,
    check: bool,
    root: Path,
    emit: Callable[[str], None] | None = None,
) -> int:
    """Write or check the compliance report output."""
    output_path = ensure_output_file(output_path)
    report_payload = dict(report)
    if check:
        if not output_path.exists():
            _emit(
                emit,
                f'Missing compliance report at {format_path(output_path, root)}.',
            )
            return 1
        current = read_text(output_path, encoding='utf-8')
        try:
            current_payload = parse_json_mapping(current)
        except (TypeError, ValueError):
            current_payload = None
        if isinstance(current_payload, dict) and 'generated_at' in current_payload:
            report_payload['generated_at'] = current_payload.get('generated_at')
            _sync_nested_generated_at(
                report_payload,
                current_payload,
                'format_template_schema',
            )
        content = dump_json_document(report_payload, indent=2, sort_keys=True) + '\n'
        if current != content:
            _emit(
                emit,
                f'Compliance report is out of date. Run {_COMPLIANCE_REPORT_COMMAND}.',
            )
            return 1
        _emit(emit, 'Compliance report is up to date.')
        return 0

    output_path = write_json_mapping_path(output_path, report, encoding='utf-8')
    _emit(emit, f'Compliance report: {format_path(output_path, root)}')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_format_selection(root: Path) -> dict[str, object]:
    json_paths = _filter_compliance_report_input_paths(
        root,
        git_ls_files(
            root,
            ['*.json'],
            include_untracked=True,
            suffixes=('.json',),
        )
        or [],
    )
    allowlist_violations = set(collect_json_allowlist_violations(root))
    disallowed_map = dict(collect_json_violations(root))
    disallowed = [{'path': rel, 'reason': reason} for rel, reason in sorted(disallowed_map.items())]
    allowed = 0
    for path in json_paths:
        rel = format_path(path, root)
        if rel in disallowed_map or rel in allowlist_violations:
            continue
        allowed += 1

    extension_violations = [
        {'path': rel, 'extension': ext} for rel, ext in collect_extension_violations(root)
    ]
    exception_report = mapping_or_empty(build_format_exception_report(root))
    exception_entries = mapping_sequence(exception_report.get('entries'))
    return {
        'json_total': len(json_paths),
        'json_allowed': allowed,
        'json_disallowed': disallowed,
        'json_allowlist_violations': sorted(allowlist_violations),
        'extension_violations': extension_violations,
        'exception_registry': {
            'path': exception_report.get('path'),
            'entry_count': len(exception_entries),
            'expired': mapping_sequence(exception_report.get('expired')),
            'issues': string_sequence(exception_report.get('issues')),
        },
    }


def _collect_command_literals(root: Path) -> dict[str, object]:
    cached = _collect_cached_command_literals(root)
    if cached is not None:
        return cached

    result = collect_command_literal_check_result(
        root,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )
    return {
        'scope_total': len(result.scope_paths),
        'violations': list(result.issues),
    }


def _collect_cached_command_literals(root: Path) -> dict[str, object] | None:
    fingerprint = command_literals_surface.compute_command_literal_fingerprint(root)
    if not fingerprint:
        return None
    entries = load_cache_entries(
        (root / command_literals_surface.DEFAULT_CACHE_PATH).resolve(),
        expected_version=command_literals_surface.CACHE_VERSION,
    )
    if not cache_entry_matches_fingerprint(
        entries,
        command_literals_surface.CACHE_KEY,
        fingerprint,
    ):
        return None
    scope_paths, _scope_notice = command_literals_surface.resolve_command_literal_scope_paths(
        root,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )
    return {
        'scope_total': len(scope_paths),
        'violations': [],
    }


def _emit(emit: Callable[[str], None] | None, message: str) -> None:
    if emit is not None:
        emit(message)


def _sync_nested_generated_at(
    report_payload: dict[str, object],
    current_payload: dict[str, object],
    key: str,
) -> None:
    nested = mapping_or_empty(report_payload.get(key))
    current_nested = mapping_or_empty(current_payload.get(key))
    if 'generated_at' in nested and 'generated_at' in current_nested:
        nested['generated_at'] = current_nested.get('generated_at')
        report_payload[key] = nested


def _iter_compliance_report_fingerprint_paths(root: Path) -> Sequence[Path]:
    suffixes = tuple(sorted(format_policy_state.EXT_ALLOWLIST))
    pathspecs = tuple(f'*{suffix}' for suffix in suffixes)
    candidates = list(
        _filter_compliance_report_input_paths(
            root,
            git_ls_files(
                root,
                pathspecs,
                include_untracked=True,
                suffixes=suffixes,
            )
            or [],
        )
    )
    candidates.extend(
        root / rel
        for rel in (
            '.config/tooling/repo/format_selection.toml',
            format_policy_exceptions.FORMAT_EXCEPTION_REGISTRY_PATH.as_posix(),
            format_template_schema.SCHEMA_REL_PATH.as_posix(),
            'resources/registry/resources.json',
            'packages/di-effect-data/src/di_effect_data/ir/runtime.py',
            'packages/di-effect-data/src/di_effect_data/ir/query.py',
        )
    )
    candidates.extend(root / rel for rel in format_template_schema.DEFAULT_TEMPLATES)
    candidates.extend(sorted(root.glob(format_template_schema.TEMPLATE_GLOB)))
    candidates.extend(_module_file_paths(__file__, format_template_schema, format_policy_state))
    candidates.extend(_module_file_paths(format_policy_exceptions))
    return _dedupe_paths(candidates)


def _compliance_report_repo_state_globs() -> Sequence[str]:
    suffixes = tuple(sorted(format_policy_state.EXT_ALLOWLIST))
    return (*(f'**/*{suffix}' for suffix in suffixes), format_template_schema.TEMPLATE_GLOB)


def _compliance_report_static_paths(root: Path) -> Sequence[Path]:
    paths = [
        root / rel
        for rel in (
            '.config/tooling/repo/format_selection.toml',
            format_policy_exceptions.FORMAT_EXCEPTION_REGISTRY_PATH.as_posix(),
            format_template_schema.SCHEMA_REL_PATH.as_posix(),
            'resources/registry/resources.json',
            'packages/di-effect-data/src/di_effect_data/ir/runtime.py',
            'packages/di-effect-data/src/di_effect_data/ir/query.py',
        )
    ]
    paths.extend(root / rel for rel in format_template_schema.DEFAULT_TEMPLATES)
    paths.extend(root / rel for rel in iter_cli_command_plane_registry_payload_paths())
    paths.extend(_module_file_paths(__file__, format_template_schema, format_policy_state))
    paths.extend(_module_file_paths(format_policy_exceptions))
    return _dedupe_paths(paths)


def _filter_compliance_report_input_paths(root: Path, paths: Iterable[Path]) -> Sequence[Path]:
    out = []
    for path in paths:
        try:
            rel = path.resolve().relative_to(root.resolve()).as_posix()
        except (OSError, ValueError):
            continue
        if format_policy_paths.is_runtime_artifact_path(rel):
            continue
        out.append(path)
    return tuple(out)


def _module_file_paths(*items: object) -> Sequence[Path]:
    paths = []
    for item in items:
        raw = item if isinstance(item, str) else getattr(item, '__file__', None)
        if raw:
            paths.append(Path(str(raw)))
    return tuple(paths)


def _dedupe_paths(paths: Iterable[Path]) -> Sequence[Path]:
    out = []
    seen = set()
    for path in paths:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        key = resolved.as_posix()
        if key in seen:
            continue
        seen.add(key)
        out.append(resolved)
    return tuple(sorted(out))


def _path_fingerprint_token(root: Path, path: Path) -> str:
    token = path_content_token(path, root=root)
    if token is not None:
        return token
    try:
        label = path.relative_to(root).as_posix()
    except ValueError:
        label = path.as_posix()
    return f'missing:{label}'


def _resolve_output_path(root: Path, output_path: Path) -> Path:
    candidate = output_path.expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    return candidate.resolve()

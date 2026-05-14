"""Sync repo-local project MCP configs from SSOT profile rendering."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_tooling.mcp.runtime.host.clients as client_host
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.io.text import read_text_optional
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.refs import git_head_branch
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.mcp.runtime.configuration.projections.payload_rendering import (
    render_local_payload,
)
from di_effect_tooling.mcp.runtime.configuration.projections.payload_rendering import (
    sanitize_local_payload,
)
from di_effect_tooling.mcp.runtime.configuration.projections.payload_rendering import (
    serialize_payload,
)
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_MCP_PROFILE
from di_effect_tooling.repo.work_tracking.policy import mcp_profile_for_provider
from di_effect_tooling.repo.work_tracking.policy import single_master_provider
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_PROFILE = WORK_TRACKING_DEFAULT_MCP_PROFILE
EXTRA_REPO_LOCAL_TARGETS_ENV = 'DI_EFFECT_REPO_LOCAL_MCP_TARGETS'
REPO_ROOT_PLACEHOLDER = '${DI_EFFECT_REPO_ROOT}'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync neutral repo-local MCP configs for agentic clients from SSOT.',
    add_completion=False,
)

_CHECK_OPTION = check_option(help_text='Check without writing changes.')

_TARGET_OPTION = typer.Option(
    None,
    '--target',
    help='Repo-local MCP config output path. Repeat to sync multiple project-local client configs.',
)

_PROFILE_OPTION = typer.Option(
    DEFAULT_PROFILE,
    '--profile',
    help='MCP shared overlay profile for the repo-local config.',
)

_PYTHON_OPTION = typer.Option(
    'python',
    '--python',
    help='Python interpreter to resolve MCP python when needed.',
)

_MCP_PYTHON_OPTION = typer.Option(
    None,
    '--mcp-python',
    help='Explicit MCP python interpreter.',
)

_ENSURE_VENV_OPTION = typer.Option(
    False,
    '--ensure-venv',
    help='Create MCP venv when missing.',
)

_SHARED_CONFIG_OPTION = typer.Option(
    None,
    '--shared-config',
    help='Shared MCP config overlay path override.',
)

_SKIP_SHARED_OPTION = typer.Option(
    False,
    '--skip-shared',
    help='Skip merging the shared MCP profile overlay.',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    check: bool = _CHECK_OPTION,
    target: Optional[List[str]] = _TARGET_OPTION,
    profile: str = _PROFILE_OPTION,
    python_cmd: str = _PYTHON_OPTION,
    mcp_python: Optional[str] = _MCP_PYTHON_OPTION,
    ensure_venv_flag: bool = _ENSURE_VENV_OPTION,
    shared_config: Optional[str] = _SHARED_CONFIG_OPTION,
    skip_shared: bool = _SKIP_SHARED_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync repo-local MCP client configs for the current workspace checkout."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Public API
# ============================================================================


def authoritative_repo_local_profile(profile: str = '') -> str:
    """Return the effective repo-local MCP profile for one checkout."""
    explicit = str(profile or '').strip()
    if explicit:
        return explicit
    provider = str(single_master_provider() or '').strip()
    resolved = str(mcp_profile_for_provider(provider) or '').strip()
    if resolved:
        return resolved
    return str(DEFAULT_PROFILE or '').strip()


def repo_local_config_paths(*, root: Path, raw_targets: object = None) -> Tuple[Path, ...]:
    """Return repo-local MCP config target paths without rendering MCP payloads."""
    root_path = Path(root).resolve()
    return tuple(
        _path_value(target_spec.get('path'))
        for target_spec in _resolve_local_target_specs(root_path, raw_targets)
    )


def inspect_repo_local_configs(
    *,
    root: Path,
    raw_targets: object = None,
    profile: str = '',
    python_cmd: str = 'python',
    mcp_python: Optional[str] = None,
    ensure_venv_flag: bool = False,
    shared_config: Optional[str] = None,
    skip_shared: bool = False,
) -> Dict[str, object]:
    """Inspect repo-local MCP configs for current, drifted, and missing state."""
    root_path = Path(root).resolve()
    resolved_profile = authoritative_repo_local_profile(profile)
    target_records, verification_error = _resolve_repo_local_target_renderings(
        root=root_path,
        raw_targets=raw_targets,
        profile=resolved_profile,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        skip_shared=skip_shared,
    )
    verification_available = not bool(verification_error)
    targets: List[Dict[str, object]] = []
    present_clients: List[str] = []
    current_clients: List[str] = []
    drifted_clients: List[str] = []
    missing_clients: List[str] = []
    unverified_clients: List[str] = []
    repair_targets: List[str] = []
    for record in target_records:
        target_state = _inspect_repo_local_target(
            record,
            verification_available=verification_available,
        )
        _collect_repo_local_target_state(
            target_state,
            present_clients=present_clients,
            current_clients=current_clients,
            drifted_clients=drifted_clients,
            missing_clients=missing_clients,
            unverified_clients=unverified_clients,
            repair_targets=repair_targets,
        )
        targets.append(mapping_or_empty(target_state.get('target')))
    status = 'current'
    if missing_clients:
        status = 'missing'
    elif drifted_clients:
        status = 'drifted'
    elif not verification_available:
        status = 'unverified'
    return {
        'root': root_path.as_posix(),
        'profile': resolved_profile,
        'status': status,
        'repair_required': bool(missing_clients or drifted_clients),
        'verification_available': verification_available,
        'verification_error': verification_error,
        'present_clients': present_clients,
        'current_clients': current_clients,
        'drifted_clients': drifted_clients,
        'missing_clients': missing_clients,
        'unverified_clients': unverified_clients,
        'repair_targets': repair_targets,
        'targets': targets,
    }


def sync_repo_local_configs(
    *,
    root: Path,
    check: bool,
    raw_targets: object = None,
    profile: str = '',
    python_cmd: str = 'python',
    mcp_python: Optional[str] = None,
    ensure_venv_flag: bool = False,
    shared_config: Optional[str] = None,
    skip_shared: bool = False,
) -> Dict[str, object]:
    """Reconcile repo-local MCP configs against the rendered SSOT payload."""
    root_path = Path(root).resolve()
    resolved_profile = authoritative_repo_local_profile(profile)
    target_records, verification_error = _resolve_repo_local_target_renderings(
        root=root_path,
        raw_targets=raw_targets,
        profile=resolved_profile,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        skip_shared=skip_shared,
    )
    if verification_error:
        return {
            'root': root_path.as_posix(),
            'profile': resolved_profile,
            'status': 'error',
            'error': verification_error,
            'target_paths': tuple(_path_value(record.get('path')) for record in target_records),
            'current_paths': (),
            'updated_paths': (),
            'drifted_paths': (),
        }
    current_paths: List[Path] = []
    updated_paths: List[Path] = []
    drifted_paths: List[Path] = []
    for record in target_records:
        target_path = _path_value(record.get('path'))
        expected_text = str(record.get('expected_text') or '')
        projection = text_artifact_projection(root_path, target_path, expected_text)
        if not projection.is_mismatched():
            current_paths.append(target_path)
            continue
        if check:
            drifted_paths.append(target_path)
            continue
        projection.write()
        _write_projection_provenance(record)
        updated_paths.append(target_path)
    status = 'current'
    if drifted_paths:
        status = 'drifted'
    elif updated_paths:
        status = 'updated'
    return {
        'root': root_path.as_posix(),
        'profile': resolved_profile,
        'status': status,
        'error': '',
        'target_paths': tuple(_path_value(record.get('path')) for record in target_records),
        'current_paths': tuple(current_paths),
        'updated_paths': tuple(updated_paths),
        'drifted_paths': tuple(drifted_paths),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    result = sync_repo_local_configs(
        root=repo_root(),
        check=bool(args.check),
        raw_targets=getattr(args, 'target', None),
        profile=str(args.profile),
        python_cmd=str(args.python_cmd),
        mcp_python=args.mcp_python,
        ensure_venv_flag=bool(args.ensure_venv_flag),
        shared_config=args.shared_config,
        skip_shared=bool(args.skip_shared),
    )
    error = str(result.get('error') or '').strip()
    if error:
        emit_line(error)
        return 1
    drifted_paths = _path_list(result.get('drifted_paths'))
    updated_paths = _path_list(result.get('updated_paths'))
    target_paths = _path_list(result.get('target_paths'))
    if drifted_paths:
        emit_line(
            'Repo-local MCP config is out of date. Run di-effect workspace mcp sync-local-clients'
        )
        for path in drifted_paths:
            emit_line('-', str(path))
        return 1
    if updated_paths:
        for path in updated_paths:
            emit_line('Updated repo-local MCP config:', str(path))
        return 0
    for path in target_paths:
        emit_line('Repo-local MCP config already up to date:', str(path))
    return 0


def _collect_repo_local_target_state(
    target_state: Dict[str, object],
    *,
    present_clients: List[str],
    current_clients: List[str],
    drifted_clients: List[str],
    missing_clients: List[str],
    unverified_clients: List[str],
    repair_targets: List[str],
) -> None:
    client = str(target_state.get('client') or '').strip()
    status = str(target_state.get('status') or '').strip()
    if bool(target_state.get('exists')) and client:
        present_clients.append(client)
    if not client:
        return
    status_lists = {
        'missing': missing_clients,
        'present': unverified_clients,
        'current': current_clients,
        'drifted': drifted_clients,
    }
    bucket = status_lists.get(status)
    if bucket is not None:
        bucket.append(client)
    repair_target = str(target_state.get('repair_target') or '').strip()
    if repair_target:
        repair_targets.append(repair_target)


def _inspect_repo_local_target(
    record: Dict[str, object],
    *,
    verification_available: bool,
) -> Dict[str, object]:
    target_path = _path_value(record.get('path'))
    client = str(record.get('client') or '').strip()
    exists = bool(target_path.is_file())
    expected_text = str(record.get('expected_text') or '')
    current_text = read_text_optional(target_path, encoding='utf-8', default='')
    if not exists:
        status = 'missing'
    elif not verification_available:
        status = 'present'
    elif current_text == expected_text:
        status = 'current'
    else:
        status = 'drifted'
    repair_target = ''
    if client and status in {'missing', 'drifted'}:
        repair_target = str(record.get('relative_path') or target_path.as_posix())
    return {
        'client': client,
        'status': status,
        'exists': exists,
        'repair_target': repair_target,
        'target': {
            'client': client,
            'target_name': str(record.get('target_name') or '').strip(),
            'path': target_path.resolve().as_posix(),
            'relative_path': str(record.get('relative_path') or '').strip(),
            'provenance_path': str(record.get('provenance_path') or '').strip(),
            'provenance': _read_projection_provenance(
                Path(str(record.get('provenance_path') or ''))
            ),
            'exists': exists,
            'status': status,
            'current': status == 'current',
            'drifted': status == 'drifted',
        },
    }


def _resolve_local_target_specs(root: Path, raw_targets: object) -> Tuple[Dict[str, object], ...]:
    values = _normalize_target_values(raw_targets)
    if not values:
        values = [
            Path(spec['config_path']).relative_to(root).as_posix()
            for spec in client_host.repo_local_client_specs(root)
        ]
        values.extend(_repo_local_targets_from_env())
    resolved: List[Dict[str, object]] = []
    seen = set()
    for raw in values:
        target_path = resolve_repo_path(root, raw)
        key = str(target_path.resolve())
        if key in seen:
            continue
        seen.add(key)
        target_name = _infer_local_target_name(target_path, root=root)
        resolved.append(
            {
                'path': target_path,
                'target_name': target_name,
                'client': _client_name_for_target_path(
                    target_path,
                    root=root,
                    target_name=target_name,
                ),
            }
        )
    return tuple(resolved)


def _infer_local_target_name(target_path: Path, *, root: Path) -> str:
    resolved = target_path.resolve()
    for spec in client_host.repo_local_client_specs(root):
        if resolved == Path(spec['config_path']).resolve():
            return str(spec['target_name'])
    return 'repo-local'


def _client_name_for_target_path(target_path: Path, *, root: Path, target_name: str) -> str:
    for spec in client_host.repo_local_client_specs(root):
        if target_path.resolve() == Path(spec['config_path']).resolve():
            return str(spec['key']).strip()
    target_client = _client_name_for_target_name(target_name)
    if target_client:
        return target_client
    parent_name = target_path.parent.name
    if target_path.name == 'mcp.json' and parent_name and parent_name != 'mcp':
        return _sanitize_client_token(parent_name)
    relative = _relative_repo_target_path(target_path, root=root)
    parts = [part for part in Path(relative).parts if part and part not in ('.', 'mcp', 'mcp.json')]
    if not parts:
        return 'custom'
    first = parts[0]
    if first.startswith('.'):
        first = first[1:]
    return _sanitize_client_token(first or target_path.parent.name or 'custom')


def _sanitize_client_token(value: str) -> str:
    normalized = re.sub(r'[^A-Za-z0-9_.-]+', '-', str(value or '').strip().lower())
    return normalized.strip('-_.') or 'custom'


def _normalize_target_values(raw_targets: object) -> List[str]:
    if raw_targets is None:
        return []
    if isinstance(raw_targets, str):
        value = raw_targets.strip()
        return [value] if value else []
    if isinstance(raw_targets, list):
        return [str(item).strip() for item in raw_targets if str(item).strip()]
    return []


def _repo_local_targets_from_env() -> List[str]:
    raw = str(os.environ.get(EXTRA_REPO_LOCAL_TARGETS_ENV) or '').strip()
    if not raw:
        return []
    parts = re.split(rf'[,{re.escape(os.pathsep)}]+', raw)
    return [part.strip() for part in parts if part.strip()]


def _resolve_repo_local_target_renderings(
    *,
    root: Path,
    raw_targets: object,
    profile: str,
    python_cmd: str,
    mcp_python: Optional[str],
    ensure_venv_flag: bool,
    shared_config: Optional[str],
    skip_shared: bool,
) -> Tuple[Tuple[Dict[str, object], ...], str]:
    target_specs = _resolve_local_target_specs(root, raw_targets)
    verification_error = ''
    rendered_payload: Optional[Dict[str, object]] = None
    rendered_by_target: Dict[str, str] = {}
    try:
        rendered_payload = render_local_payload(
            root=root,
            python_cmd=python_cmd,
            mcp_python=mcp_python,
            ensure_venv_flag=ensure_venv_flag,
            shared_config=shared_config,
            skip_shared=skip_shared,
            profile=profile,
        )
    except (ConfigError, OSError, RuntimeError, TypeError, ValueError, SystemExit) as exc:
        verification_error = str(exc).strip() or exc.__class__.__name__
    records: List[Dict[str, object]] = []
    checkout = _projection_checkout_state(root)
    for target_spec in target_specs:
        target_path = _path_value(target_spec.get('path'))
        target_name = str(target_spec.get('target_name') or 'repo-local')
        client = str(target_spec.get('client') or '').strip()
        rendered = ''
        if rendered_payload is not None:
            rendered = rendered_by_target.get(target_name, '')
            if not rendered:
                payload = sanitize_local_payload(
                    rendered_payload,
                    root=root,
                    target=target_name,
                )
                rendered = serialize_payload(payload)
                rendered_by_target[target_name] = rendered
        records.append(
            {
                'client': client,
                'target_name': target_name,
                'path': target_path.resolve(),
                'relative_path': _relative_repo_target_path(target_path, root=root),
                'provenance_path': _projection_provenance_path(target_path),
                'projection': _projection_provenance(
                    root=root,
                    client=client,
                    target_name=target_name,
                    target_path=target_path,
                    profile=profile,
                    checkout=checkout,
                ),
                'expected_text': rendered,
            }
        )
    return tuple(records), verification_error


def _client_name_for_target_name(target_name: str) -> str:
    target = str(target_name or '').strip()
    if target == 'repo-local-ai':
        return 'ai'
    if target == 'repo-local-junie':
        return 'junie'
    return ''


def _relative_repo_target_path(target_path: Path, *, root: Path) -> str:
    resolved_target = target_path.resolve()
    resolved_root = root.resolve()
    try:
        return resolved_target.relative_to(resolved_root).as_posix()
    except ValueError:
        return resolved_target.as_posix()


def _projection_provenance_path(target_path: Path) -> Path:
    return target_path.with_name(f'{target_path.name}.di-effect.json')


def _projection_checkout_state(root: Path) -> Dict[str, str]:
    root_path = Path(root).resolve()
    return {
        'branch': str(git_head_branch(root_path) or '').strip(),
        'head_sha': str(git_head_sha(root_path) or '').strip(),
    }


def _projection_provenance(
    *,
    root: Path,
    client: str,
    target_name: str,
    target_path: Path,
    profile: str,
    checkout: Dict[str, str],
) -> Dict[str, object]:
    return {
        'schema_version': 1,
        'kind': 'di-effect.repo-local-mcp-projection',
        'client': client,
        'target_name': target_name,
        'profile': profile,
        'repo_root': REPO_ROOT_PLACEHOLDER,
        'target_path': _portable_projection_target_path(target_path, root=root),
        'relative_path': _relative_repo_target_path(target_path, root=root),
        'checkout': dict(checkout),
        'generated_by': 'di_effect_tooling.mcp.runtime.configuration.projections.local_clients',
    }


def _portable_projection_target_path(target_path: Path, *, root: Path) -> str:
    relative = _relative_repo_target_path(target_path, root=root)
    if not relative.startswith('/'):
        return f'{REPO_ROOT_PLACEHOLDER}/{relative}'
    return relative


def _write_projection_provenance(record: Dict[str, object]) -> None:
    provenance_path = _path_value(record.get('provenance_path'))
    provenance = mapping_or_empty(record.get('projection'))
    if not provenance:
        return
    text_artifact_projection(
        Path(),
        provenance_path,
        dump_json_mapping(provenance, indent=2) + '\n',
    ).write()


def _read_projection_provenance(path: Path) -> Dict[str, object]:
    try:
        from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

        return mapping_or_empty(load_json_mapping(path)) if path.is_file() else {}
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {}


def _path_value(value: object) -> Path:
    if isinstance(value, Path):
        return value
    return Path(str(value or ''))


def _path_list(value: object) -> List[Path]:
    if not isinstance(value, (list, tuple)):
        return []
    return [_path_value(item) for item in value]


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

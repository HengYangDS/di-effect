#!/usr/bin/env python
"""Sync repo-local AI MCP config from SSOT profile rendering."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_tooling.mcp.cli as mcp_cli
from di_effect_stdlib.config.loaders.files import dump_json_mapping
from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.mcp.runtime.config import load_repo_example_template_env_values
from di_effect_tooling.mcp.runtime.config import normalize_mcp_payload_for_host
from di_effect_tooling.mcp.runtime.config import sanitize_mcp_payload_for_target
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.spec import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_DIRECT_ENV_KEYS
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_REPO_PATH_ENV_KEYS
from di_effect_tooling.mcp.runtime.venv import resolve_mcp_python
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.mcp_service_scope import normalize_changed_paths
from di_effect_tooling.repo.mcp_service_scope import resolve_configured_required_services
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_MCP_PROFILE
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_TARGET = Path('.ai/mcp/mcp.json')
DEFAULT_PROFILE = WORK_TRACKING_DEFAULT_MCP_PROFILE
SQLITE_URL_PREFIX = 'sqlite:///'
TRACKED_REPO_LOCAL_ENV_KEYS = frozenset(
    (*MCP_TEMPLATE_DIRECT_ENV_KEYS, *MCP_TEMPLATE_REPO_PATH_ENV_KEYS)
)
_WINDOWS_ABSOLUTE_PATH_RE = re.compile(r'^[A-Za-z]:[\\/]')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync repo-local AI MCP config from SSOT.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    target: str = typer.Option(
        DEFAULT_TARGET.as_posix(),
        '--target',
        help='Repo-local MCP config output path.',
    ),
    profile: str = typer.Option(
        DEFAULT_PROFILE,
        '--profile',
        help='MCP shared overlay profile for the repo-local config.',
    ),
    python_cmd: str = typer.Option(
        'python',
        '--python',
        help='Python interpreter to resolve MCP python when needed.',
    ),
    mcp_python: Optional[str] = typer.Option(
        None,
        '--mcp-python',
        help='Explicit MCP python interpreter.',
    ),
    ensure_venv_flag: bool = typer.Option(
        False,
        '--ensure-venv',
        help='Create MCP venv when missing.',
    ),
    shared_config: Optional[str] = typer.Option(
        None,
        '--shared-config',
        help='Shared MCP config overlay path override.',
    ),
    skip_shared: bool = typer.Option(
        False,
        '--skip-shared',
        help='Skip merging the shared MCP profile overlay.',
    ),
    required_services_from_diff: bool = typer.Option(
        False,
        '--required-services-from-diff',
        help='Escalate the repo-local MCP profile when the current diff requires provider-specific servers.',
    ),
    base: Optional[str] = typer.Option(
        None,
        '--base',
        help='Base git ref used with --required-services-from-diff.',
    ),
    head: Optional[str] = typer.Option(
        None,
        '--head',
        help='Head git ref used with --required-services-from-diff.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        check=check,
        target=target,
        profile=profile,
        python_cmd=python_cmd,
        mcp_python=mcp_python,
        ensure_venv_flag=ensure_venv_flag,
        shared_config=shared_config,
        skip_shared=skip_shared,
        required_services_from_diff=required_services_from_diff,
        base=base,
        head=head,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Sync the repo-local MCP config file."""
    root = repo_root()
    target_path = resolve_repo_path(root, str(args.target))
    resolved_profile = _resolve_effective_profile(root=root, args=args)
    rendered_payload = _render_local_payload(
        root=root,
        python_cmd=str(args.python_cmd),
        mcp_python=args.mcp_python,
        ensure_venv_flag=bool(args.ensure_venv_flag),
        shared_config=args.shared_config,
        skip_shared=bool(args.skip_shared),
        profile=resolved_profile,
    )
    payload = _sanitize_local_payload(rendered_payload, root=root)
    rendered = _serialize_payload(payload)
    current = read_text_optional(target_path, encoding='utf-8', default='')
    if current == rendered:
        emit_line('Repo-local MCP config already up to date:', str(target_path))
        return 0
    if bool(args.check):
        emit_line('Repo-local MCP config is out of date. Run scripts.sync.sync_local_mcp_config')
        emit_line('-', str(target_path))
        return 1
    _write_text_atomically(target_path, rendered)
    emit_line('Updated repo-local MCP config:', str(target_path))
    return 0


def _write_text_atomically(path: Path, content: str) -> None:
    """Write text by replacing the target only after the temp file is complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_raw = tempfile.mkstemp(
        prefix='.{0}.'.format(path.name),
        suffix='.tmp',
        dir=str(path.parent),
        text=True,
    )
    temp_path = Path(temp_raw)
    os.close(handle)
    try:
        write_text(temp_path, content, encoding='utf-8', newline='\n')
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def _resolve_effective_profile(*, root: Path, args: SimpleNamespace) -> str:
    """Resolve the MCP profile after optional diff-sensitive escalation."""
    profile = str(getattr(args, 'profile', DEFAULT_PROFILE) or DEFAULT_PROFILE).strip()
    if not bool(getattr(args, 'required_services_from_diff', False)):
        return profile
    required_services = _resolve_required_services_from_diff(
        root,
        base=getattr(args, 'base', None),
        head=getattr(args, 'head', None),
    )
    return _profile_for_required_services(required_services, current_profile=profile)


def _resolve_required_services_from_diff(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> List[str]:
    """Resolve required MCP services from the current diff scope."""
    changed = git_changed_files(root, base, head, include_untracked=True) or []
    return cast(
        List[str],
        resolve_configured_required_services(normalize_changed_paths(changed)),
    )


def _profile_for_required_services(
    required_services: List[str],
    *,
    current_profile: str,
) -> str:
    """Return the minimum compatible profile for one required service set."""
    if 'gitlab' in required_services:
        return cast(str, mcp_profile_for_provider('gitlab'))
    if 'youtrack' in required_services:
        return cast(str, mcp_profile_for_provider('youtrack'))
    return current_profile


def _sanitize_local_payload(
    payload: Dict[str, object],
    *,
    root: Optional[Path] = None,
    runtime_spec: Optional[McpRuntimeSpec] = None,
) -> Dict[str, object]:
    """Apply repo-local safety overrides for the tracked MCP config payload.

    Args:
        payload (Dict[str, object]): Rendered MCP payload.
        root (Optional[Path]): Repository root override.
        runtime_spec (Optional[McpRuntimeSpec]): Runtime policy override.

    Returns:
        Dict[str, object]: Sanitized payload safe to commit as repo-local config.
    """
    sanitized = sanitize_mcp_payload_for_target(payload, target='repo-local-ai')
    if sanitized is None:
        sanitized = payload
    host_normalized = normalize_mcp_payload_for_host(sanitized, runtime_spec=runtime_spec)
    if host_normalized is not None:
        sanitized = host_normalized
    root_path = (root or repo_root()).resolve()
    sample_values = _build_repo_local_sample_values(root_path)
    return _normalize_tracked_repo_local_payload(
        sanitized,
        root=root_path,
        sample_values=sample_values,
    )


def _build_repo_local_sample_values(root: Path) -> Dict[str, str]:
    """Build safe sample values for tracked repo-local MCP env fields.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, str]: Safe replacement values derived from tracked template contracts.
    """
    values = dict(MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES)
    try:
        env_values = load_repo_example_template_env_values(root)
    except Exception:  # noqa: BLE001 - safe fallback to tracked sample values only
        return values
    for key, value in env_values.items():
        values[key] = _normalize_repo_local_example_value(value, root=root)
    return values


def _normalize_tracked_repo_local_payload(
    payload: Dict[str, object],
    *,
    root: Path,
    sample_values: Dict[str, str],
) -> Dict[str, object]:
    """Normalize tracked repo-local MCP payload paths and env values.

    Args:
        payload (Dict[str, object]): Payload to normalize in place.
        root (Path): Repository root.
        sample_values (Dict[str, str]): Safe replacement values for tracked env keys.

    Returns:
        Dict[str, object]: Normalized payload.
    """
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return payload
    for server in servers.values():
        if not isinstance(server, dict):
            continue
        _normalize_repo_local_server_payload(server, root=root, sample_values=sample_values)
    return payload


def _normalize_repo_local_server_payload(
    server: Dict[str, object],
    *,
    root: Path,
    sample_values: Dict[str, str],
) -> None:
    """Normalize one tracked repo-local MCP server payload in place.

    Args:
        server (Dict[str, object]): Server payload to normalize.
        root (Path): Repository root.
        sample_values (Dict[str, str]): Safe replacement values for tracked env keys.
    """
    command = server.get('command')
    if isinstance(command, str):
        server['command'] = _normalize_repo_local_path_token(command, root=root)

    args = server.get('args')
    if isinstance(args, list):
        server['args'] = [
            _normalize_repo_local_path_token(arg, root=root) if isinstance(arg, str) else arg
            for arg in args
        ]

    env = server.get('env')
    if not isinstance(env, dict):
        return
    for key, raw in tuple(env.items()):
        if not isinstance(raw, str):
            continue
        if key == 'PYTHONPATH':
            env[key] = _normalize_repo_local_pythonpath(raw, root=root)
            continue
        if key in TRACKED_REPO_LOCAL_ENV_KEYS:
            env[key] = sample_values.get(key, raw)
            continue
        env[key] = _normalize_repo_local_path_token(raw, root=root)


def _normalize_repo_local_pythonpath(value: str, *, root: Path) -> str:
    """Rewrite repo-root absolute PYTHONPATH entries into portable relative entries.

    Args:
        value (str): Raw PYTHONPATH value.
        root (Path): Repository root.

    Returns:
        str: Normalized PYTHONPATH value.
    """
    parts, separator = _split_repo_local_path_list(value)
    if not parts:
        return value
    normalized_parts = [_normalize_repo_local_path_token(part, root=root) for part in parts]
    return separator.join(normalized_parts)


def _split_repo_local_path_list(value: str) -> Tuple[List[str], str]:
    """Split a path-list value while preserving Windows-style separators on POSIX hosts."""
    raw = str(value or '')
    if not raw:
        return [], os.pathsep
    if ';' in raw:
        separator = ';'
        return [part for part in raw.split(separator) if part], separator
    if os.pathsep == ':' and _WINDOWS_ABSOLUTE_PATH_RE.match(raw.strip()):
        return [raw], ':'
    separator = os.pathsep
    if separator in raw:
        return [part for part in raw.split(separator) if part], separator
    return [raw], separator


def _normalize_repo_local_path_token(value: str, *, root: Path) -> str:
    """Normalize one repo-managed path token to a repo-relative string when safe.

    Args:
        value (str): Raw string value.
        root (Path): Repository root.

    Returns:
        str: Normalized string value.
    """
    raw = str(value or '').strip()
    if not raw:
        return raw
    if raw.startswith(SQLITE_URL_PREFIX):
        return SQLITE_URL_PREFIX + _normalize_repo_local_path_token(
            raw[len(SQLITE_URL_PREFIX) :],
            root=root,
        )
    relative = _repo_relative_from_absolute(raw, root=root)
    if relative is None:
        return raw.replace('\\', '/')
    return _render_repo_relative_path(relative)


def _normalize_repo_local_example_value(value: str, *, root: Path) -> str:
    """Normalize one safe example value for tracked repo-local rendering.

    Args:
        value (str): Example value from tracked env sources.
        root (Path): Repository root.

    Returns:
        str: Normalized example value.
    """
    return _normalize_repo_local_path_token(str(value), root=root)


def _repo_relative_from_absolute(value: str, *, root: Path) -> Optional[str]:
    """Return repo-relative suffix when one absolute path lives under the repo root.

    Args:
        value (str): Candidate path string.
        root (Path): Repository root.

    Returns:
        Optional[str]: Relative suffix, or None when the value is not under the repo root.
    """
    normalized = str(value or '').strip().replace('\\', '/')
    root_text = str(root.resolve()).replace('\\', '/').rstrip('/')
    if not normalized or not root_text:
        return None
    normalized_key = normalized.lower()
    root_key = root_text.lower()
    if normalized_key == root_key:
        return ''
    prefix = root_text + '/'
    if normalized_key.startswith(prefix.lower()):
        return normalized[len(prefix) :]
    return None


def _render_repo_relative_path(relative: str) -> str:
    """Render one repo-relative path token for tracked repo-local MCP payloads.

    Args:
        relative (str): Repo-relative suffix.

    Returns:
        str: Portable relative path token.
    """
    normalized = str(relative or '').strip().replace('\\', '/')
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized if normalized else '.'


def _render_local_payload(
    *,
    root: Path,
    python_cmd: str,
    mcp_python: Optional[str],
    ensure_venv_flag: bool,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: str,
    runtime_spec: Optional[McpRuntimeSpec] = None,
) -> Dict[str, object]:
    """Render one repo-local MCP payload from the shared SSOT configuration."""
    assembly = mcp_cli._load_mcp_assembly_or_exit(root=root)  # noqa: SLF001
    effective_runtime_spec = runtime_spec or load_mcp_runtime_spec(root=root)
    resolved_python = resolve_mcp_python(
        str(root),
        mcp_python,
        python_cmd,
        ensure_venv_flag,
        spec=effective_runtime_spec,
    )
    template, shared = mcp_cli._load_template_and_shared_overlay(  # noqa: SLF001
        repo_root=str(root),
        mcp_python=resolved_python,
        shared_config=shared_config,
        skip_shared=skip_shared,
        profile=profile,
        assembly=assembly,
    )
    merged = mcp_cli._merge_template_with_shared(template=template, shared=shared)  # noqa: SLF001
    mcp_cli._assert_no_unresolved_template_vars(merged, source='repo-local MCP payload')  # noqa: SLF001
    mcp_cli._assert_memory_db_path_hygiene(  # noqa: SLF001
        merged,
        root=root,
        source='repo-local MCP payload',
    )
    return cast(Dict[str, object], merged)


def _serialize_payload(payload: Dict[str, object]) -> str:
    """Serialize one rendered MCP payload into stable JSON text."""
    return cast(str, dump_json_mapping(payload, indent=2)) + '\n'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI application."""
    return cast(int, run_app(app))


if __name__ == '__main__':
    raise SystemExit(main())

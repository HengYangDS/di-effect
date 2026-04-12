"""Unified MCP CLI private helpers.

Responsibility: Hold private helper logic for MCP CLI commands.
Usage: Imported by `di_effect_tooling.mcp.cli`; not a public entry surface.
Boundary: Private implementation helpers only; command registration stays in cli.py.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from copy import deepcopy
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.mcp.runtime.assembly import McpAssembly
from di_effect_tooling.mcp.runtime.clients import available_client_names
from di_effect_tooling.mcp.runtime.config import merge_mcp_config
from di_effect_tooling.mcp.runtime.config import normalize_mcp_payload_for_host
from di_effect_tooling.mcp.runtime.config import read_json
from di_effect_tooling.mcp.runtime.config import render_template
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.config import sanitize_mcp_payload_for_target
from di_effect_tooling.mcp.runtime.config import write_json
from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.targets import LOCAL_CLIENT_TARGET
from di_effect_tooling.mcp.runtime.targets import load_mcp_target_rules
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_STRICT_RENDER_KEYS
from di_effect_tooling.mcp.runtime.template_contract import collect_memory_db_path_hygiene_issues
from di_effect_tooling.mcp.runtime.template_contract import collect_unresolved_template_vars

# ============================================================================
# Helpers
# ============================================================================


def _cli_module():
    """Return the public CLI module for compatibility-bound runtime lookups."""
    from di_effect_tooling.mcp import cli as cli_module

    return cli_module


def _emit_mcp_report(
    title: str,
    *,
    report_type: str,
    sections: List[Dict[str, object]],
    level: str = 'info',
) -> None:
    """Emit one structured MCP report.

    Args:
        title (str): Report title.
        report_type (str): Stable report type token.
        sections (List[Dict[str, object]]): Structured section payloads.
        level (str): Log level label.
    """
    cli_module = _cli_module()
    cli_module.emit_report(
        render_report_payload(title, sections),
        level=level,
        report_type=report_type,
        report_title=title,
        report_sections=sections,
    )


def _collect_doctor_required_executables(
    managed_payload: Dict[str, object],
    *,
    client_configs: Iterable[Dict[str, str]],
    runtime_spec: McpRuntimeSpec,
    resolved_python: str,
) -> Set[str]:
    """Collect required bare executables from managed payloads for doctor checks.

    Args:
        managed_payload (Dict[str, object]): Managed MCP payload under inspection.
        client_configs (Iterable[Dict[str, str]]): Client config payloads to validate.
        runtime_spec (McpRuntimeSpec): MCP runtime spec for host normalization.
        resolved_python (str): Resolved MCP Python executable token.

    Returns:
        Set[str]: Bare executables that doctor should verify on PATH.
    """
    executables: Set[str] = set()
    for payload in _iter_doctor_managed_payloads(
        managed_payload,
        client_configs=client_configs,
        runtime_spec=runtime_spec,
    ):
        executables.update(
            _collect_doctor_payload_executables(payload, resolved_python=resolved_python)
        )
    return executables


def _collect_required_managed_servers(
    managed_payload: Dict[str, object],
    *,
    target: Optional[str],
    runtime_spec: McpRuntimeSpec,
) -> Tuple[str, ...]:
    """Return required managed server names for one target-specific MCP payload.

    Args:
        managed_payload (Dict[str, object]): Managed MCP payload under inspection.
        target (Optional[str]): Target alias/name used for payload adaptation.
        runtime_spec (McpRuntimeSpec): MCP runtime spec for host normalization.

    Returns:
        Tuple[str, ...]: Required server names expected in the concrete target config.
    """
    adapted = sanitize_mcp_payload_for_target(managed_payload, target=target)
    target_payload = adapted or managed_payload
    normalized = normalize_mcp_payload_for_host(target_payload, runtime_spec=runtime_spec)
    expected_payload = normalized or target_payload
    servers = _require_mcp_servers_map(expected_payload, source='doctor target payload')
    return tuple(sorted(str(name).strip() for name in servers if str(name).strip()))


def _doctor_requires_youtrack_runtime(managed_payload: Dict[str, object]) -> bool:
    """Return whether one managed payload requires local YouTrack runtime checks."""
    try:
        servers = _require_mcp_servers_map(managed_payload, source='managed MCP payload')
    except SystemExit:
        return False
    return 'youtrack' in servers


def _iter_doctor_managed_payloads(
    managed_payload: Dict[str, object],
    *,
    client_configs: Iterable[Dict[str, str]],
    runtime_spec: McpRuntimeSpec,
) -> Tuple[Dict[str, object], ...]:
    """Return distinct managed payload variants relevant to doctor validation.

    Args:
        managed_payload (Dict[str, object]): Base managed MCP payload.
        client_configs (Iterable[Dict[str, str]]): Client config payloads to inspect.
        runtime_spec (McpRuntimeSpec): MCP runtime spec for host normalization.

    Returns:
        Tuple[Dict[str, object], ...]: Distinct managed payload variants that doctor should inspect.
    """
    payloads: List[Dict[str, object]] = [managed_payload]
    seen_targets: Set[str] = set()
    for client in client_configs:
        target_name = _resolve_client_mcp_target(client)
        if target_name is None or target_name in seen_targets:
            continue
        seen_targets.add(target_name)
        sanitized = sanitize_mcp_payload_for_target(managed_payload, target=target_name)
        adapted = sanitized or managed_payload
        normalized = normalize_mcp_payload_for_host(adapted, runtime_spec=runtime_spec)
        payloads.append(normalized or adapted)
    if 'repo-local-ai' in seen_targets:
        return tuple(payloads)
    sanitized = sanitize_mcp_payload_for_target(managed_payload, target='repo-local-ai')
    adapted = sanitized or managed_payload
    normalized = normalize_mcp_payload_for_host(adapted, runtime_spec=runtime_spec)
    payloads.append(normalized or adapted)
    return tuple(payloads)


def _collect_doctor_payload_executables(
    payload: Dict[str, object],
    *,
    resolved_python: str,
) -> Set[str]:
    """Collect bare executable commands that doctor should resolve on PATH.

    Args:
        payload (Dict[str, object]): Managed MCP payload to inspect.
        resolved_python (str): Resolved MCP Python executable token.

    Returns:
        Set[str]: Bare executable names that should be discoverable on PATH.
    """
    executables: Set[str] = set()
    servers = _require_mcp_servers_map(payload, source='doctor managed payload')
    normalized_python = resolved_python.strip().lower()
    for server in servers.values():
        if not isinstance(server, dict):
            continue
        server_payload = cast(Dict[str, object], server)
        command = server_payload.get('command')
        executable = _normalize_doctor_executable(command, resolved_python=normalized_python)
        if executable is not None:
            executables.add(executable)
    return executables


def _normalize_doctor_executable(
    command: object,
    *,
    resolved_python: str,
) -> Optional[str]:
    """Return one PATH-resolved executable name for doctor checks, if applicable.

    Args:
        command (object): Raw launcher command candidate.
        resolved_python (str): Resolved MCP Python executable token.

    Returns:
        Optional[str]: Bare executable name to check, or ``None`` when no PATH lookup is needed.
    """
    if not isinstance(command, str):
        return None
    normalized = command.strip()
    if not normalized:
        return None
    if '/' in normalized or '\\' in normalized:
        return None
    if normalized.lower() == resolved_python:
        return None
    return normalized


def _doctor_executable_check_name(executable: str) -> str:
    """Return a stable doctor check name for one executable.

    Args:
        executable (str): Executable name reported by doctor.

    Returns:
        str: Stable check identifier for the executable.
    """
    token = ''.join(ch.lower() if ch.isalnum() else '_' for ch in executable).strip('_')
    return 'exe_{0}'.format(token or 'command')


def _build_doctor_host_launcher_policy_payload(
    runtime_spec: McpRuntimeSpec,
) -> Dict[str, object]:
    """Return host launcher policy details for doctor diagnostics.

    Args:
        runtime_spec (McpRuntimeSpec): MCP runtime spec providing host launcher policy rules.

    Returns:
        Dict[str, object]: Serializable host launcher policy details for diagnostics.
    """
    policy = runtime_spec.host_command_policy
    return {
        'wrapper_commands': list(policy.wrapper_commands),
        'windows_wrapper_suffix': policy.windows_wrapper_suffix,
        'windows_preserve_suffixes': list(policy.windows_preserve_suffixes),
        'posix_strip_suffixes': list(policy.posix_strip_suffixes),
    }


def _resolve_install_client_configs(args: SimpleNamespace) -> List[Dict[str, str]]:
    """Resolve MCP client config targets for install.

    Args:
        args (SimpleNamespace): Parsed install arguments.

    Returns:
        List[Dict[str, str]]: Selected client config descriptors.

    Raises:
        SystemExit: If client selection is invalid or resolves to an empty set.
    """
    cli_module = _cli_module()
    try:
        client_configs = cli_module.resolve_clients(
            args.clients,
            skip_ai=args.skip_ai,
            overrides=_collect_install_client_overrides(args),
            strict=True,
        )
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if client_configs:
        return client_configs
    names = ', '.join(available_client_names())
    raise SystemExit(f'No MCP clients selected. Available clients: {names}.')


def _collect_install_client_overrides(args: SimpleNamespace) -> Dict[str, str]:
    """Collect install-time client config path overrides.

    Args:
        args (SimpleNamespace): Parsed install arguments.

    Returns:
        Dict[str, str]: Client-key to config-path override mapping.
    """
    overrides: Dict[str, str] = {}
    if args.junie_config:
        overrides['junie'] = args.junie_config
    if args.ai_config:
        overrides['ai'] = args.ai_config
    return overrides


def _write_install_client_configs(
    client_configs: Iterable[Dict[str, str]],
    *,
    managed_payload: Dict[str, object],
    managed_server_names: Set[str],
    runtime_spec: McpRuntimeSpec,
) -> None:
    """Write merged managed MCP payloads to the selected clients.

    Args:
        client_configs (Iterable[Dict[str, str]]): Selected client config descriptors.
        managed_payload (Dict[str, object]): Fully rendered managed MCP payload.
        managed_server_names (Set[str]): Server names owned by install flows.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.
    """
    for client in client_configs:
        existing_payload = read_json(client['config_path'])
        payload = _merge_managed_client_payload(
            existing=existing_payload,
            managed=managed_payload,
            managed_server_names=managed_server_names,
        )
        target_name = _resolve_client_mcp_target(client)
        if target_name is not None:
            sanitized = sanitize_mcp_payload_for_target(payload, target=target_name)
            if sanitized is not None:
                payload = sanitized
        normalized = normalize_mcp_payload_for_host(payload, runtime_spec=runtime_spec)
        if normalized is not None:
            payload = normalized
        write_json(client['config_path'], payload)
        emit_line('Updated MCP config:', client['config_path'])


def _update_install_pycharm(
    *,
    args: SimpleNamespace,
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    default_server_names: Iterable[str],
    assembly: McpAssembly,
) -> None:
    """Update PyCharm MCP settings for install when enabled.

    Args:
        args (SimpleNamespace): Parsed install arguments.
        template (Dict[str, object]): Rendered base MCP payload.
        shared (Optional[Dict[str, object]]): Rendered shared overlay payload.
        default_server_names (Iterable[str]): Default PyCharm-enabled server names.
        assembly (McpAssembly): Loaded MCP assembly model.

    Raises:
        SystemExit: If PyCharm config root resolution fails.
    """
    if args.skip_pycharm:
        return
    pycharm_servers_value = args.pycharm_servers
    if _should_enable_all_pycharm_servers(
        value=pycharm_servers_value,
        shared=shared,
        shared_config=args.shared_config,
        profile=args.profile,
        assembly=assembly,
    ):
        pycharm_servers_value = 'all'
    cli_module = _cli_module()
    server_names = cli_module._resolve_pycharm_servers(
        pycharm_servers_value,
        template,
        shared,
        default_server_names,
    )
    try:
        pycharm_root = cli_module.resolve_pycharm_root(args.pycharm_config_root)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    xml_path = cli_module.update_pycharm_servers(pycharm_root, server_names)
    emit_line('Updated PyCharm MCP config:', xml_path)


def _resolve_shared_overlay(
    repo_root: str,
    mcp_python: str,
    *,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: Optional[str],
    assembly: Optional[McpAssembly] = None,
) -> Optional[Dict[str, object]]:
    """Resolve and render a shared MCP overlay from file or profile.

    Args:
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.
        shared_config (Optional[str]): Shared config file override.
        skip_shared (bool): Whether to skip shared overlays.
        profile (Optional[str]): Shared overlay profile.
        assembly (Optional[McpAssembly]): Optional preloaded assembly model.

    Returns:
        Optional[Dict[str, object]]: Rendered shared overlay payload.

    Raises:
        SystemExit: If profile is unknown, assembly config is invalid, or shared_config is missing.
    """
    if skip_shared:
        return None
    repo_root_path = Path(repo_root)
    model = assembly or _load_mcp_assembly_or_exit(root=repo_root_path)
    normalized_profile = _normalize_shared_profile(profile, assembly=model)
    try:
        model.canonical_profile(normalized_profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc
    if shared_config:
        overlay_path = Path(shared_config).expanduser().resolve()
        if not overlay_path.exists():
            raise SystemExit(f'Shared MCP config not found: {overlay_path}')
        return render_template(overlay_path, repo_root, mcp_python)
    canonical_profile = _canonical_shared_profile(normalized_profile, assembly=model)
    return _render_profile_overlay(canonical_profile, repo_root, mcp_python, assembly=model)


def _load_template_and_shared_overlay(
    *,
    repo_root: str,
    mcp_python: str,
    shared_config: Optional[str],
    skip_shared: bool,
    profile: Optional[str],
    assembly: McpAssembly,
) -> Tuple[Dict[str, object], Optional[Dict[str, object]]]:
    """Load rendered base template and optional shared overlay payload.

    Args:
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.
        shared_config (Optional[str]): Optional shared overlay path override.
        skip_shared (bool): Whether shared overlay loading is disabled.
        profile (Optional[str]): Shared profile or alias value.
        assembly (McpAssembly): Loaded MCP assembly model.

    Returns:
        Tuple[Dict[str, object], Optional[Dict[str, object]]]: Rendered base template and optional shared overlay payload.

    Raises:
        SystemExit: If base template loading fails or shared overlay resolution fails.
    """
    cli_module = _cli_module()
    try:
        template_text = cli_module.load_template_text()
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    template = cli_module.render_template_text(template_text, repo_root, mcp_python)
    shared = cli_module._resolve_shared_overlay(
        repo_root,
        mcp_python,
        shared_config=shared_config,
        skip_shared=skip_shared,
        profile=profile,
        assembly=assembly,
    )
    return template, shared


def _merge_template_with_shared(
    *,
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
) -> Dict[str, object]:
    """Return merged payload with shared overlay applied before base template.

    Args:
        template (Dict[str, object]): Rendered base template payload.
        shared (Optional[Dict[str, object]]): Optional shared overlay payload.

    Returns:
        Dict[str, object]: Merged MCP payload.
    """
    merged: Dict[str, object] = {}
    if shared:
        merged = merge_mcp_config(merged, shared, overwrite=False)
    return merge_mcp_config(merged, template, overwrite=True)


def _collect_managed_server_names(
    *,
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    assembly: McpAssembly,
) -> Set[str]:
    """Collect server names managed by repo MCP install flows.

    Args:
        template (Dict[str, object]): Rendered base template payload.
        shared (Optional[Dict[str, object]]): Optional rendered shared overlay payload.
        assembly (McpAssembly): MCP assembly model for component-declared servers.

    Returns:
        Set[str]: Server names that should be refreshed or removed by install.
    """
    names = set(_require_mcp_servers_map(template, source='base template').keys())
    if shared:
        names.update(_require_mcp_servers_map(shared, source='shared overlay').keys())
    for component in assembly.components.values():
        servers = component.get('servers')
        if not isinstance(servers, tuple):
            continue
        for server_name in servers:
            if isinstance(server_name, str) and server_name.strip():
                names.add(server_name)
    return names


def _merge_managed_client_payload(
    *,
    existing: Optional[Dict[str, object]],
    managed: Dict[str, object],
    managed_server_names: Set[str],
) -> Dict[str, object]:
    """Merge one managed MCP payload with any custom non-managed client servers.

    Repo-managed server definitions are refreshed from scratch. Custom client-local servers such as
    JetBrains are preserved when they are not part of the repo-managed surface.

    Args:
        existing (Optional[Dict[str, object]]): Existing client config payload.
        managed (Dict[str, object]): Fully rendered repo-managed payload.
        managed_server_names (Set[str]): Server names owned by repo install flows.

    Returns:
        Dict[str, object]: Payload ready to write to disk.
    """
    result: Dict[str, object] = {}
    if existing:
        for key, value in existing.items():
            if key in {'_comment', 'mcpServers'}:
                continue
            result[key] = deepcopy(value)

    result_servers: Dict[str, object] = {}
    if existing:
        existing_servers = existing.get('mcpServers')
        if isinstance(existing_servers, dict):
            for name, config in existing_servers.items():
                if not isinstance(name, str) or name in managed_server_names:
                    continue
                result_servers[name] = deepcopy(config)

    managed_servers = _require_mcp_servers_map(managed, source='managed MCP payload')
    for name, config in managed_servers.items():
        result_servers[name] = deepcopy(config)
    result['mcpServers'] = result_servers
    return result


def _load_mcp_assembly_or_exit(*, root: Path) -> McpAssembly:
    """Load MCP assembly config and translate ConfigError into CLI SystemExit.

    Args:
        root (Path): Input root.

    Returns:
        McpAssembly: Computed result.

    Raises:
        SystemExit: Raised when the operation fails.
    """
    cli_module = _cli_module()
    try:
        return cli_module.load_mcp_assembly(root=root)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc


def _normalize_shared_profile(profile: Optional[str], *, assembly: McpAssembly) -> str:
    """Normalize a shared profile value.

    Args:
        profile (Optional[str]): Raw profile value.
        assembly (McpAssembly): Loaded MCP assembly config.

    Returns:
        str: Lower-cased profile name, defaulting from assembly when missing.
    """
    return assembly.normalize_profile(profile)


def _canonical_shared_profile(profile: Optional[str], *, assembly: McpAssembly) -> str:
    """Resolve profile aliases to canonical profile names.

    Args:
        profile (Optional[str]): Raw or aliased shared profile value.
        assembly (McpAssembly): Loaded MCP assembly config.

    Returns:
        str: Canonical shared profile name.

    Raises:
        SystemExit: If profile cannot be resolved from assembly.
    """
    normalized_profile = _normalize_shared_profile(profile, assembly=assembly)
    try:
        return assembly.canonical_profile(normalized_profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc


def _render_profile_overlay(
    profile: str,
    repo_root: str,
    mcp_python: str,
    *,
    assembly: McpAssembly,
) -> Optional[Dict[str, object]]:
    """Render a canonical shared profile overlay.

    Args:
        profile (str): Canonical shared profile.
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter.
        assembly (McpAssembly): Loaded assembly model for profile resolution.

    Returns:
        Optional[Dict[str, object]]: Rendered overlay payload.

    Raises:
        SystemExit: If profile assembly mapping is invalid.
    """
    try:
        exports = assembly.profile_exports(profile)
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc
    merged: Dict[str, object] = {'mcpServers': {}}
    merged_servers = _require_mcp_servers_map(merged, source='profile overlay')
    rendered_resources: Dict[str, Dict[str, object]] = {}
    for export in exports:
        resource_name = cast(str, export['resource'])
        source_server = cast(str, export['source_server'])
        export_name = cast(str, export['export_name'])
        if resource_name not in rendered_resources:
            resource_text = _load_component_template_text(resource_name)
            rendered_resources[resource_name] = render_template_text(
                resource_text,
                repo_root,
                mcp_python,
            )
        segment_overlay = rendered_resources[resource_name]
        segment_servers = _require_mcp_servers_map(
            segment_overlay,
            source='profile component overlay',
        )
        if source_server not in segment_servers:
            message = 'MCP component resource "{0}" does not define source server "{1}"'.format(
                resource_name,
                source_server,
            )
            raise SystemExit(message)
        merged_servers[export_name] = deepcopy(segment_servers[source_server])
    servers = _require_mcp_servers_map(merged, source='profile overlay')
    if not servers:
        return None
    return merged


def _load_component_template_text(resource_name: str) -> str:
    """Load MCP component template text from pkgdata.

    Args:
        resource_name (str): MCP pkgdata template filename.

    Returns:
        str: Template text.

    Raises:
        SystemExit: If template resource is missing.
    """
    try:
        payload = read_mcp_pkgdata_text(
            resource_name,
            required=True,
            missing_prefix='Missing MCP template resource',
        )
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    return payload or ''


def _mcp_available() -> bool:
    """Return whether MCP dependencies are available.

    Returns:
        bool: True when MCP deps import successfully.
    """
    cli_module = _cli_module()
    required_modules = (
        'anyio',
        'mcp.client.session',
        'mcp.client.stdio',
    )
    for module_name in required_modules:
        try:
            spec = cli_module.importlib.util.find_spec(module_name)
        except ModuleNotFoundError:
            return False
        if spec is None:
            return False
    return True


def _run_smoke_subprocess(args: SimpleNamespace, resolved_python: str, resolved_root: str) -> int:
    """Run smoke tests in a subprocess when MCP is missing.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.
        resolved_python (str): Python interpreter path.
        resolved_root (str): Repository root path.

    Returns:
        int: Subprocess return code.
    """
    cli_module = _cli_module()
    cmd = [resolved_python, '-m', 'di_effect_tooling.mcp', 'smoke', '--mcp-python', resolved_python]
    if args.repo_root_path:
        cmd.extend(['--repo-root', args.repo_root_path])
    if args.timeout:
        cmd.extend(['--timeout', str(args.timeout)])
    if args.servers:
        cmd.extend(['--servers', args.servers])
    if args.mcp_config:
        cmd.extend(['--mcp-config', args.mcp_config])
    if args.use_ai_config:
        cmd.append('--use-ai-config')
    if args.use_junie_config:
        cmd.append('--use-junie-config')
    if args.use_repo_local_ai_config:
        cmd.append('--use-repo-local-ai-config')
    if not args.write_event:
        cmd.append('--no-event-log')
    if args.event_log_path:
        cmd.extend(['--event-log-path', str(args.event_log_path)])
    env = dict(os.environ)
    env['PYTHONPATH'] = cli_module.build_pythonpath(Path(resolved_root))
    result = cli_module.run_command(cmd, cwd=Path(resolved_root), env=env)
    return result.returncode


def _parse_csv(value: Optional[str]) -> List[str]:
    """Parse a comma-separated string into tokens.

    Args:
        value (Optional[str]): Comma-separated value.

    Returns:
        List[str]: Parsed tokens.
    """
    if not value:
        return []
    return [token.strip() for token in value.split(',') if token.strip()]


def _resolve_smoke_config_source(args: SimpleNamespace, config_path: Optional[str]) -> str:
    """Resolve smoke config source label for event payloads.

    Args:
        args (SimpleNamespace): Parsed CLI args.
        config_path (Optional[str]): Resolved config path used by smoke.

    Returns:
        str: Config source label.
    """
    if bool(args.use_ai_config):
        return 'ai_config'
    if bool(args.use_junie_config):
        return 'junie_config'
    if bool(args.use_repo_local_ai_config):
        return 'repo_local_ai_config'
    if config_path:
        return 'explicit_config'
    return 'rendered_template'


def _assert_no_unresolved_template_vars(payload: Dict[str, object], *, source: str) -> None:
    """Fail when rendered MCP payload still contains unresolved ``${NAME}`` placeholders.

    Args:
        payload (Dict[str, object]): Rendered MCP payload to validate.
        source (str): Source label used in error messages.

    Raises:
        SystemExit: If unresolved placeholders are detected.
    """
    unresolved = _collect_unresolved_template_vars(payload)
    unresolved_required = [
        (value_path, name)
        for value_path, name in unresolved
        if name in MCP_TEMPLATE_STRICT_RENDER_KEYS
    ]
    if not unresolved_required:
        return
    preview_limit = 5
    preview = '; '.join(
        [f'{value_path} -> ${{{name}}}' for value_path, name in unresolved_required[:preview_limit]]
    )
    remaining = len(unresolved_required) - preview_limit
    suffix = ''
    if remaining > 0:
        suffix = f'; ... ({remaining} more)'
    raise SystemExit(
        f'Unresolved MCP template placeholders detected in {source}: {preview}{suffix}'
    )


def _validate_install_payloads(
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    *,
    root: Path,
) -> None:
    """Validate install payloads before writing merged MCP configs.

    Args:
        template (Dict[str, object]): Rendered base template payload.
        shared (Optional[Dict[str, object]]): Rendered shared overlay payload.
        root (Path): Resolved repository root.
    """
    _assert_no_unresolved_template_vars(template, source='base template')
    _assert_memory_db_path_hygiene(template, root=root, source='base template')
    if shared:
        _assert_no_unresolved_template_vars(shared, source='shared overlay')
        _assert_memory_db_path_hygiene(shared, root=root, source='shared overlay')


def _collect_unresolved_template_vars(
    payload: object,
    *,
    path: str = '$',
) -> List[Tuple[str, str]]:
    """Collect unresolved ``${NAME}`` placeholders from nested payload values.

    Args:
        payload (object): Payload node.
        path (str): Dot/index path for diagnostics.

    Returns:
        List[Tuple[str, str]]: Unresolved placeholder records as ``(path, name)`` tuples.
    """
    return collect_unresolved_template_vars(payload, path=path)


def _assert_memory_db_path_hygiene(
    payload: Dict[str, object],
    *,
    root: Path,
    source: str,
) -> None:
    """Fail when MCP memory storage points to an unsafe repo-local path.

    Args:
        payload (Dict[str, object]): Rendered MCP payload to validate.
        root (Path): Resolved repository root.
        source (str): Source label for error reporting.

    Raises:
        SystemExit: If one or more memory DB path issues are detected.
    """
    issues = _collect_memory_db_path_hygiene_issues(payload, root=root)
    if not issues:
        return
    joined = '; '.join(issues)
    raise SystemExit(f'Unsafe MCP memory storage config detected in {source}: {joined}')


def _collect_memory_db_path_hygiene_issues(
    payload: Dict[str, object],
    *,
    root: Path,
) -> List[str]:
    """Collect memory-local DB path hygiene issues for repo-local paths.

    Args:
        payload (Dict[str, object]): Rendered MCP payload to validate.
        root (Path): Resolved repository root.

    Returns:
        List[str]: Validation issues; empty when compliant or memory-local is absent.
    """
    return collect_memory_db_path_hygiene_issues(payload, root=root)


def _resolve_gate_required_servers(
    profile: Optional[str],
    stage: str,
    extra_required: Optional[str],
    *,
    assembly: Optional[McpAssembly] = None,
) -> List[str]:
    """Resolve required server names for a gate run.

    Args:
        profile (Optional[str]): Shared profile.
        stage (str): Normalized gate stage.
        extra_required (Optional[str]): Extra comma-separated required servers.
        assembly (Optional[McpAssembly]): Loaded MCP assembly config.

    Returns:
        List[str]: Ordered unique required servers.

    Raises:
        SystemExit: If stage/profile keys are unknown.
    """
    cli_module = _cli_module()
<<<<<<< HEAD
    model = assembly or cli_module._load_mcp_assembly_or_exit(root=cli_module.resolve_repo_root(None))
||||||| cdf0a5b61
=======
    model = assembly or cli_module._load_mcp_assembly_or_exit(
        root=cli_module.resolve_repo_root(None)
    )
>>>>>>> dev
    canonical_profile = cli_module._canonical_shared_profile(profile, assembly=model)
    try:
        required = model.resolve_gate_required_servers(
            canonical_profile,
            stage,
            extra_required=_parse_csv(extra_required),
        )
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc
    return list(required)


def _resolve_gate_invalid_servers(
    required_servers: Iterable[str],
    server_map: Dict[str, object],
) -> List[str]:
    """Return required servers that lack a valid command/url endpoint.

    Args:
        required_servers (Iterable[str]): Server names required by the gate.
        server_map (Dict[str, object]): Mapping of server names to server payloads.

    Returns:
        List[str]: Required server names with no valid `command` or `url`.
    """
    invalid: List[str] = []
    for server_name in required_servers:
        if server_name not in server_map or not _has_gate_endpoint(server_map[server_name]):
            invalid.append(server_name)
    return invalid


def _has_gate_endpoint(raw_server: object) -> bool:
    """Return whether an MCP server payload has a non-empty command or URL.

    Args:
        raw_server (object): MCP server payload object.

    Returns:
        bool: True when `command` or `url` is present and non-empty.
    """
    if not isinstance(raw_server, dict):
        return False
    server_payload = cast(Dict[str, object], raw_server)
    command = server_payload.get('command')
    if isinstance(command, str) and command.strip():
        return True
    url = server_payload.get('url')
    return bool(isinstance(url, str) and url.strip())


def _resolve_gate_event_path(root: Path, event_log_path: Optional[str]) -> Path:
    """Resolve the gate event log path.

    Args:
        root (Path): Repository root path.
        event_log_path (Optional[str]): Optional explicit event log path.

    Returns:
        Path: Absolute event log path.
    """
    if event_log_path:
        return Path(event_log_path).expanduser().resolve()
    return (root / 'var' / 'tools' / 'mcp' / 'events.jsonl').resolve()


def _append_gate_event(path: Path, payload: Dict[str, object]) -> None:
    """Append a gate event payload as a JSONL line.

    Args:
        path (Path): JSONL event file path.
        payload (Dict[str, object]): Event fields to append.
    """
    _append_mcp_event(path, event='mcp_gate', payload=payload)


def _append_mcp_event(path: Path, *, event: str, payload: Dict[str, object]) -> None:
    """Append an MCP event payload as a JSONL line.

    Args:
        path (Path): JSONL event file path.
        event (str): Event type.
        payload (Dict[str, object]): Event fields to append.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    envelope: Dict[str, object] = {
        'event': event,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
    }
    envelope.update(payload)
    append_jsonl_mapping(path, envelope, ensure_parent=True)


def _resolve_pycharm_servers(
    value: Optional[str],
    template: Dict[str, object],
    shared: Optional[Dict[str, object]],
    default_names: Iterable[str],
) -> List[str]:
    """Resolve PyCharm server names to enable.

    Args:
        value (Optional[str]): Comma-separated names or "all".
        template (Dict[str, object]): Base MCP template data.
        shared (Optional[Dict[str, object]]): Shared MCP overlay data.
        default_names (Iterable[str]): Default server names.

    Returns:
        List[str]: Resolved server names.
    """
    if value:
        if value.strip().lower() == 'all':
            names = set(_require_mcp_servers_map(template, source='base template').keys())
            if shared:
                names.update(_require_mcp_servers_map(shared, source='shared overlay').keys())
            return sorted(names)
        return _parse_csv(value)
    return list(default_names)


def _require_mcp_servers_map(payload: Dict[str, object], *, source: str) -> Dict[str, object]:
    """Require ``mcpServers`` object field from an MCP payload.

    Args:
        payload (Dict[str, object]): Input payload.
        source (str): Input source.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        SystemExit: Raised when the operation fails.
    """
    if 'mcpServers' not in payload:
        raise SystemExit(f'Missing "mcpServers" object in {source}.')
    servers = payload['mcpServers']
    if not isinstance(servers, dict):
        raise SystemExit(f'Expected "mcpServers" object in {source}.')
    return cast(Dict[str, object], servers)


def _should_enable_all_pycharm_servers(
    *,
    value: Optional[str],
    shared: Optional[Dict[str, object]],
    shared_config: Optional[str],
    profile: Optional[str],
    assembly: McpAssembly,
) -> bool:
    """Return whether install should auto-enable all PyCharm MCP servers.

    Args:
        value (Optional[str]): Explicit --pycharm-servers value.
        shared (Optional[Dict[str, object]]): Resolved shared overlay payload.
        shared_config (Optional[str]): Explicit shared config override path.
        profile (Optional[str]): Selected shared profile.
        assembly (McpAssembly): Loaded MCP assembly config.

    Returns:
        bool: True when all merged servers should be enabled in PyCharm by default.
    """
    if value is not None:
        return False
    if not shared:
        return False
    if shared_config:
        return True
    canonical_profile = _canonical_shared_profile(profile, assembly=assembly)
    return not assembly.is_default_profile(canonical_profile)


def _resolve_client_mcp_target(client: Dict[str, str]) -> Optional[str]:
    """Return the tracked MCP target for one client, when declared.

    Args:
        client (Dict[str, str]): Selected local client descriptor.

    Returns:
        Optional[str]: Target alias/name used for payload adaptation, or ``None`` when no target rules are declared for the client.
    """
    client_key = str(client.get('key', '')).strip().lower()
    if not client_key:
        return None
    rules = load_mcp_target_rules()
    if not rules.has_target(client_key):
        return None
    return client_key


def _diagnose_mcp_config_path(
    config_path: Path,
    *,
    target: Optional[str],
    runtime_spec: McpRuntimeSpec,
    required_managed_servers: Tuple[str, ...] = (),
) -> Tuple[bool, str]:
    """Diagnose a concrete MCP config file.

    Args:
        config_path (Path): MCP config file path.
        target (Optional[str]): Target alias/name whose tracked payload mutations must already be applied.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.
        required_managed_servers (Tuple[str, ...]): Managed server names that must remain present in
            the concrete config after target-specific adaptation.

    Returns:
        Tuple[bool, str]: Boolean status and human-readable detail.
    """
    if not config_path.is_file():
        return False, f'{config_path} not found'
    try:
        payload = read_json(config_path)
    except json.JSONDecodeError as exc:
        return False, f'{config_path} contains invalid JSON: {exc.msg}'
    except TypeError as exc:
        return False, f'{config_path}: {exc}'
    if payload is None:
        return False, f'{config_path} is empty'
    try:
        servers = _require_mcp_servers_map(payload, source=str(config_path))
    except SystemExit as exc:
        return False, str(exc)
    if not servers:
        return False, f'{config_path} defines no MCP servers'
    if target is not None:
        sanitized = sanitize_mcp_payload_for_target(payload, target=target)
        normalized = normalize_mcp_payload_for_host(sanitized, runtime_spec=runtime_spec)
        missing_required_servers = _collect_missing_target_servers(
            servers,
            target=target,
            required_managed_servers=required_managed_servers,
        )
        if normalized != payload or missing_required_servers:
            return False, _build_target_drift_detail(
                config_path,
                payload,
                normalized,
                runtime_spec=runtime_spec,
                missing_required_servers=missing_required_servers,
            )
    return True, f'{config_path} ({len(servers)} servers)'


def _collect_missing_target_servers(
    servers: Dict[str, object],
    *,
    target: str,
    required_managed_servers: Tuple[str, ...] = (),
) -> Tuple[str, ...]:
    """Return required managed servers missing from one target-specific config payload.

    Args:
        servers (Dict[str, object]): Parsed MCP server map.
        target (str): Target alias/name used for adaptation.
        required_managed_servers (Tuple[str, ...]): Managed server names that must remain present in
            the concrete config payload.

    Returns:
        Tuple[str, ...]: Missing managed server names required by the tracked target family.
    """
    rules = load_mcp_target_rules()
    canonical_target = rules.canonical_target(target)
    required_servers = list(required_managed_servers)
    if canonical_target == LOCAL_CLIENT_TARGET and 'desktop-commander' not in required_servers:
        required_servers.append('desktop-commander')
    return tuple(sorted(name for name in required_servers if name not in servers))


def _build_target_drift_detail(
    config_path: Path,
    payload: Dict[str, object],
    sanitized: Optional[Dict[str, object]],
    *,
    runtime_spec: McpRuntimeSpec,
    missing_required_servers: Tuple[str, ...] = (),
) -> str:
    """Describe why a target-adapted MCP config needs tracked rules reapplied.

    Args:
        config_path (Path): Config file path being diagnosed.
        payload (Dict[str, object]): Original parsed MCP config payload.
        sanitized (Optional[Dict[str, object]]): Sanitized payload after local-safety filtering.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.
        missing_required_servers (Tuple[str, ...]): Managed servers required by the tracked
            target that are absent from the concrete config payload.

    Returns:
        str: Human-readable remediation detail for the safety drift.
    """
    issues: List[str] = []
    original_servers = _require_mcp_servers_map(payload, source=str(config_path))
    sanitized_payload = sanitized or {}
    sanitized_servers = _require_mcp_servers_map(
        sanitized_payload,
        source=f'sanitized {config_path}',
    )
    for server_name in missing_required_servers:
        issues.append('add {0}'.format(server_name))
    if (
        'desktop-commander' not in missing_required_servers
        and 'desktop-commander' in original_servers
        and 'desktop-commander' not in sanitized_servers
    ):
        issues.append('remove desktop-commander')
    if original_servers.get('memory') != sanitized_servers.get('memory'):
        issues.append('replace semantic memory with official server-memory')
    original_cmd_wrappers = _payload_uses_windows_wrappers(
        payload,
        runtime_spec=runtime_spec,
    )
    sanitized_cmd_wrappers = _payload_uses_windows_wrappers(
        sanitized_payload,
        runtime_spec=runtime_spec,
    )
    if original_cmd_wrappers != sanitized_cmd_wrappers:
        if sanitized_cmd_wrappers:
            wrapper_suffix = runtime_spec.host_command_policy.windows_wrapper_suffix
            issues.append(
                'rewrite managed launchers to Windows {0} wrappers'.format(wrapper_suffix)
            )
        else:
            issues.append('remove Windows launcher wrappers for the current host')
    detail = ', '.join(issues) or 'reapply tracked target rules'
    return f'{config_path} needs refresh: {detail}'


def _payload_uses_windows_wrappers(
    payload: Dict[str, object],
    *,
    runtime_spec: McpRuntimeSpec,
) -> bool:
    """Return whether any MCP server command uses the tracked Windows wrapper suffix.

    Args:
        payload (Dict[str, object]): Rendered MCP payload.
        runtime_spec (McpRuntimeSpec): Runtime policy for host normalization.

    Returns:
        bool: True when any server command uses the tracked Windows wrapper suffix.
    """
    wrapper_suffix = runtime_spec.host_command_policy.windows_wrapper_suffix.lower()
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return False
    for server in servers.values():
        if not isinstance(server, dict):
            continue
        server_payload = cast(Dict[str, object], server)
        command = server_payload.get('command')
        if isinstance(command, str) and command.strip().lower().endswith(wrapper_suffix):
            return True
    return False

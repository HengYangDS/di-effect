"""Structured section builders for MCP CLI reports.

Responsibility: Convert MCP CLI payloads into reusable section payloads for human output.
Usage: Import from `di_effect_tooling.mcp.cli` when emitting MCP report sections.
Boundary: Formatting only; no command execution, filesystem mutation, or network I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import cast

from di_effect_tooling.cli.mcp_reporting import mcp_format_doctor_check
from di_effect_tooling.cli.mcp_reporting import mcp_join_human_list
from di_effect_tooling.cli.mcp_reporting import mcp_status_label
from di_effect_tooling.cli.mcp_reporting import repo_local_ai_config_path
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.config.mcp_clients import default_ai_path
from di_effect_tooling.config.mcp_clients import default_junie_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'mcp_assembly_report_sections',
    'mcp_doctor_report_sections',
    'mcp_gate_report_sections',
    'mcp_paths_report_sections',
    'mcp_profile_report_sections',
]

# ============================================================================
# Public API
# ============================================================================


def mcp_doctor_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP doctor report sections.

    Args:
        payload (Dict[str, object]): MCP doctor payload to summarize.

    Returns:
        List[Dict[str, object]]: Structured report sections for human-facing rendering.
    """
    checks = cast(List[Dict[str, object]], payload.get('checks') or [])
    managed_launchers = cast(List[str], payload.get('managed_launchers') or [])
    optional_launchers = cast(List[str], payload.get('optional_launchers') or [])
    host_launcher_policy = cast(Dict[str, object], payload.get('host_launcher_policy') or {})
    required_failures = 0
    optional_findings = 0
    for entry in checks:
        if bool(entry.get('ok')):
            continue
        if bool(entry.get('required')):
            required_failures += 1
        else:
            optional_findings += 1
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', mcp_status_label(bool(payload.get('ok')))),
                ('Mode', 'strict' if bool(payload.get('strict')) else 'default'),
                ('Checks', len(checks)),
                ('Required failures', required_failures),
                ('Optional findings', optional_findings),
            ],
        )
    ]
    if managed_launchers or optional_launchers or host_launcher_policy:
        sections.append(
            section_payload(
                'Launchers',
                rows=[
                    ('Managed', mcp_join_human_list(managed_launchers)),
                    ('Optional', mcp_join_human_list(optional_launchers)),
                    (
                        'Windows wrapper suffix',
                        str(host_launcher_policy.get('windows_wrapper_suffix') or '-'),
                    ),
                ],
            )
        )
    if checks:
        sections.append(
            section_payload(
                'Checks',
                bullets=[mcp_format_doctor_check(entry) for entry in checks],
            )
        )
    return sections


def mcp_gate_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP gate report sections.

    Args:
        payload (Dict[str, object]): MCP gate payload to summarize.

    Returns:
        List[Dict[str, object]]: Structured report sections for gate summaries.
    """
    required_servers = cast(List[str], payload.get('required_servers') or [])
    available_servers = cast(List[str], payload.get('available_servers') or [])
    missing_servers = cast(List[str], payload.get('missing_servers') or [])
    invalid_servers = cast(List[str], payload.get('invalid_servers') or [])
    memory_db_issues = cast(List[str], payload.get('memory_db_issues') or [])
    summary_rows = [
        ('Status', mcp_status_label(bool(payload.get('ok')))),
        ('Profile', str(payload.get('profile') or '-')),
        ('Stage', str(payload.get('stage') or '-')),
        ('Strict', bool(payload.get('strict'))),
        ('Required servers', len(required_servers)),
        ('Available servers', len(available_servers)),
    ]
    event_path = str(payload.get('event_path') or '').strip()
    if event_path:
        summary_rows.append(('Event log', event_path))
    sections = [section_payload('Summary', rows=summary_rows)]
    sections.append(
        section_payload(
            'Required Servers',
            bullets=required_servers or ['(none)'],
        )
    )
    if missing_servers:
        sections.append(section_payload('Missing Servers', bullets=missing_servers))
    if invalid_servers:
        sections.append(section_payload('Invalid Servers', bullets=invalid_servers))
    if memory_db_issues:
        sections.append(section_payload('Memory DB Hygiene', bullets=memory_db_issues))
    if available_servers:
        sections.append(
            section_payload(
                'Available Servers',
                body=[mcp_join_human_list(available_servers)],
            )
        )
    return sections


def mcp_profile_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP profile report sections.

    Args:
        payload (Dict[str, object]): MCP profile payload to summarize.

    Returns:
        List[Dict[str, object]]: Structured report sections for profile details.
    """
    aliases = cast(List[str], payload.get('aliases') or [])
    provider_selection = cast(Dict[str, str], payload.get('provider_selection') or {})
    components = cast(List[Dict[str, object]], payload.get('components') or [])
    required_env = cast(List[str], payload.get('required_env') or [])
    gate_required_by_stage = cast(Dict[str, List[str]], payload.get('gate_required_by_stage') or {})
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Profile', str(payload.get('canonical_profile') or '-')),
                ('Aliases', mcp_join_human_list(aliases)),
                ('Description', str(payload.get('description') or '(none)') or '(none)'),
            ],
        )
    ]
    if provider_selection:
        sections.append(
            section_payload(
                'Providers',
                rows=[
                    (capability_name, provider_name)
                    for capability_name, provider_name in provider_selection.items()
                ],
            )
        )
    if components:
        component_rows = []
        for component in components:
            component_servers = cast(List[str], component.get('servers') or [])
            component_name = str(component.get('name') or '-')
            component_resource = str(component.get('resource') or '-')
            component_rows.append(
                (
                    component_name,
                    '{0} -> {1}'.format(
                        component_resource,
                        mcp_join_human_list(component_servers),
                    ),
                )
            )
        sections.append(section_payload('Components', rows=component_rows))
    sections.append(
        section_payload(
            'Environment',
            rows=[('Required env', mcp_join_human_list(required_env))],
        )
    )
    if gate_required_by_stage:
        sections.append(
            section_payload(
                'Gate Requirements',
                rows=[
                    (stage_name, mcp_join_human_list(names))
                    for stage_name, names in gate_required_by_stage.items()
                ],
            )
        )
    return sections


def mcp_assembly_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP assembly report sections.

    Args:
        payload (Dict[str, object]): MCP assembly payload to summarize.

    Returns:
        List[Dict[str, object]]: Structured report sections for assembly diagnostics.
    """
    capabilities = cast(List[str], payload.get('capabilities') or [])
    gate_stages = cast(List[str], payload.get('gate_stages') or [])
    canonical_profiles = cast(List[str], payload.get('canonical_profiles') or [])
    contract_profiles = cast(List[str], payload.get('contract_profiles') or [])
    selected_profiles = cast(List[str], payload.get('selected_profiles') or [])
    aliases = cast(Dict[str, str], payload.get('aliases') or {})
    issues = cast(List[str], payload.get('issues') or [])
    missing_env = cast(Dict[str, List[str]], payload.get('missing_env') or {})
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', mcp_status_label(bool(payload.get('ok')))),
                ('Schema version', payload.get('schema_version')),
                ('Default profile', str(payload.get('default_profile') or '-')),
                ('Profiles checked', len(selected_profiles)),
            ],
        ),
        section_payload(
            'Assembly',
            rows=[
                ('Selected profiles', mcp_join_human_list(selected_profiles)),
                ('Capabilities', mcp_join_human_list(capabilities)),
                ('Gate stages', mcp_join_human_list(gate_stages)),
                ('Canonical profiles', mcp_join_human_list(canonical_profiles)),
                ('Contract profiles', mcp_join_human_list(contract_profiles)),
            ],
        ),
    ]
    if aliases:
        sections.append(
            section_payload(
                'Aliases',
                rows=[(key, value) for key, value in sorted(aliases.items())],
            )
        )
    if issues:
        sections.append(section_payload('Issues', bullets=issues))
    if missing_env:
        sections.append(
            section_payload(
                'Missing Environment',
                rows=[
                    (profile_name, mcp_join_human_list(names))
                    for profile_name, names in sorted(missing_env.items())
                ],
            )
        )
    return sections


def mcp_paths_report_sections(*, root: Path, pycharm_root: str) -> List[Dict[str, object]]:
    """Build structured MCP paths report sections.

    Args:
        root (Path): Repository root used to resolve repo-local config paths.
        pycharm_root (str): JetBrains data root resolved for the active workstation.

    Returns:
        List[Dict[str, object]]: Structured report sections for MCP path defaults.
    """
    return [
        section_payload(
            'Summary',
            rows=[
                ('Repo root', str(root)),
                ('PyCharm root', pycharm_root),
                ('Junie config', default_junie_path()),
                ('AI config', default_ai_path()),
                ('Repo-local AI config', repo_local_ai_config_path(root)),
            ],
        )
    ]

"""Structured section builders for MCP CLI reports.

Responsibility: Convert MCP CLI payloads into reusable section payloads for human output.
Usage: Import from MCP CLI command modules when emitting MCP report sections.
Boundary: Formatting only; no command execution, filesystem mutation, or network I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import cast

from di_effect_tooling.cli.reporting.mcp.format import mcp_client_path_rows
from di_effect_tooling.cli.reporting.mcp.format import mcp_format_doctor_check
from di_effect_tooling.cli.reporting.mcp.format import mcp_join_human_list
from di_effect_tooling.cli.reporting.mcp.format import mcp_repo_local_client_path_rows
from di_effect_tooling.cli.reporting.mcp.format import mcp_status_label
from di_effect_tooling.cli.reporting.presentation import section_payload

# ============================================================================
# Public API
# ============================================================================


def mcp_doctor_report_sections(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Build structured MCP doctor report sections."""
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
    """Build structured MCP gate report sections."""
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
    """Build structured MCP profile report sections."""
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
                    f'{component_resource} -> {mcp_join_human_list(component_servers)}',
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
    """Build structured MCP assembly report sections."""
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


def mcp_paths_report_sections(
    *,
    root: Path,
    pycharm_root: str,
    clients: Iterable[Dict[str, str]],
    repo_local_clients: Iterable[Dict[str, str]],
) -> List[Dict[str, object]]:
    """Build structured MCP paths report sections."""
    rows = [
        ('Repo root', str(root)),
        ('PyCharm root', pycharm_root),
    ]
    rows.extend(mcp_client_path_rows(clients, label_suffix=' config'))
    rows.extend(mcp_repo_local_client_path_rows(repo_local_clients, label_suffix=' config'))
    return [
        section_payload(
            'Summary',
            rows=rows,
        )
    ]

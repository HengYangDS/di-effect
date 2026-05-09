"""OpenSpec full-chain drill runtime.

Responsibility: build and execute the retained OpenSpec full-chain drill with canonical report payloads.
Usage: call `collect_drill_report(...)` from package CLI modules or focused runtime tests.
Boundary: local process execution and artifact assembly only; terminal output and final report writes belong in sibling CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.mcp.servers.spec_native import spec_bridge_status
from di_effect_tooling.process.commands.discovery import resolve_openspec_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.reporting import build_command_result_row
from di_effect_tooling.process.commands.results.reporting import parse_json_text
from di_effect_tooling.process.commands.rows import build_command_row
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.runtime import (
    build_repo_runtime_check_command,
)
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_MCP_PROFILE
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Types and Constants
# ============================================================================

REPORT_SCHEMA_VERSION = 2
DEFAULT_TIMEOUT_SECONDS = 120
OPENSPEC_DRILL_MCP_PROFILE = WORK_TRACKING_DEFAULT_MCP_PROFILE
_CONTAINER_MCP_SMOKE_TOOL = 'repo.openspec.check.container-mcp-smoke'
_TOOLCHAIN_PROBE_TOOL = 'repo.openspec.check.toolchain-probe'

# ============================================================================
# Public API
# ============================================================================


def collect_drill_report(
    root: Path,
    *,
    output_json: str,
    output_markdown: str,
    timeout_seconds: int,
    continue_on_failure: bool,
) -> Dict[str, object]:
    """Execute the full drill and return one JSON-ready payload."""
    mcp_smoke_json = OPENSPEC_ARTIFACTS.mcp_smoke.named_report_json('full_chain')
    container_mcp_smoke_json = OPENSPEC_ARTIFACTS.mcp_smoke.named_report_json(
        'full_chain_container'
    )
    routing_json = OPENSPEC_ARTIFACTS.routing_signals.named_report_json('full_chain')
    routing_markdown_source = (
        OPENSPEC_ARTIFACTS.routing_signals.report_markdown
        or OPENSPEC_ARTIFACTS.routing_signals.named_report_json('full_chain').replace(
            '.json', '.md'
        )
    )
    routing_markdown = routing_markdown_source.replace(
        '.md',
        '.full_chain.md',
    )
    runtime_contract_json = OPENSPEC_ARTIFACTS.runtime_contract.named_report_json('full_chain')
    probe_json = OPENSPEC_ARTIFACTS.toolchain_probe.named_report_json('full_chain')
    artifacts = _DrillArtifacts(
        output_json=output_json,
        output_markdown=output_markdown,
        mcp_smoke_json=mcp_smoke_json,
        container_mcp_smoke_json=container_mcp_smoke_json,
        routing_json=routing_json,
        routing_markdown=routing_markdown,
        runtime_contract_json=runtime_contract_json,
        probe_json=probe_json,
    )
    activation_contract = activation_contract_snapshot(root)

    steps: List[Dict[str, object]] = []
    for step in build_steps(
        routing_json=routing_json,
        routing_markdown=routing_markdown,
        mcp_smoke_json=mcp_smoke_json,
        container_mcp_smoke_json=container_mcp_smoke_json,
        runtime_contract_json=runtime_contract_json,
        probe_json=probe_json,
    ):
        result = run_step(
            root=root,
            label=str(step['label']),
            command=string_sequence(step.get('command')),
            timeout_seconds=timeout_seconds,
            required=bool(step.get('required', True)),
            artifact_path=step.get('artifact_path'),
            capture_report_json=bool(step.get('capture_report_json', False)),
        )
        steps.append(result)
        if bool(step.get('required', True)) and not bool(result['ok']) and not continue_on_failure:
            break

    return _build_drill_report_payload(
        steps=steps,
        activation_contract=activation_contract,
        artifacts=artifacts,
        bridge_status=spec_bridge_status(),
    )


def build_steps(
    *,
    routing_json: str,
    routing_markdown: str,
    mcp_smoke_json: str,
    container_mcp_smoke_json: str,
    runtime_contract_json: str,
    probe_json: str,
) -> List[Dict[str, object]]:
    """Return the ordered full-drill step matrix."""
    openspec_base = resolve_strict_openspec_command()
    taxonomy_check_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.taxonomy.check'
    )
    change_completeness_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.checks.change_completeness'
    )
    spec_deltas_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas'
    )
    capability_profiles_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.checks.capability_profiles'
    )
    routing_signals_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.routing.signals',
        '--output-json',
        routing_json,
        '--output-markdown',
        routing_markdown,
    )
    return [
        build_command_row([*openspec_base, '--version'], label='openspec version', required=True),
        build_command_row([*openspec_base, 'list', '--json'], label='openspec list', required=True),
        build_command_row(
            [*openspec_base, 'schema', 'which', 'di-effect-spec-driven'],
            label='openspec schema which',
            required=True,
        ),
        build_command_row(
            [*openspec_base, 'schema', 'validate', 'di-effect-spec-driven'],
            label='openspec schema validate',
            required=True,
        ),
        build_command_row(
            [*openspec_base, 'templates', '--schema', 'di-effect-spec-driven', '--json'],
            label='openspec templates',
            required=True,
        ),
        build_command_row(
            [*openspec_base, 'validate', '--changes'],
            label='openspec validate changes',
            required=True,
        ),
        build_command_row(
            [*openspec_base, 'validate', '--specs'],
            label='openspec validate specs',
            required=True,
        ),
        build_command_row(
            change_completeness_command,
            label='check_openspec_change_completeness',
            required=True,
        ),
        build_command_row(
            spec_deltas_command,
            label='check_spec_deltas',
            required=True,
        ),
        build_command_row(
            capability_profiles_command,
            label='check_openspec_capability_profiles',
            required=True,
        ),
        build_command_row(
            build_control_plane_check_command('backend'),
            label='check_agent_backend_contract',
            required=True,
        ),
        build_command_row(
            taxonomy_check_command,
            label='check_openspec_taxonomy_overview',
            required=True,
        ),
        build_command_row(
            routing_signals_command,
            label='routing_signals',
            required=True,
            artifact_path=routing_json,
        ),
        build_command_row(
            build_required_command_plane_tool_command(
                'repo.check.mcp.render',
                '--profile',
                OPENSPEC_DRILL_MCP_PROFILE,
            ),
            label='mcp render openspec',
            required=True,
            artifact_path=mcp_smoke_json,
            capture_report_json=True,
        ),
        build_command_row(
            build_required_command_plane_tool_command(
                _CONTAINER_MCP_SMOKE_TOOL,
                '--report-json',
                container_mcp_smoke_json,
            ),
            label='mcp smoke openspec (container)',
            required=False,
            artifact_path=container_mcp_smoke_json,
        ),
        build_command_row(
            build_repo_runtime_check_command('agentic-toolchain'),
            label='check_agentic_toolchain_runtime',
            required=True,
            artifact_path=runtime_contract_json,
            capture_report_json=True,
        ),
        build_command_row(
            build_required_command_plane_tool_command(
                _TOOLCHAIN_PROBE_TOOL,
                '--report-json',
                probe_json,
                '--continue-on-failure',
            ),
            label='run_spec_toolchain_probe',
            required=True,
            artifact_path=probe_json,
        ),
        build_command_row(
            build_required_command_plane_tool_command(
                'repo.check.mcp.render',
                '--profile',
                OPENSPEC_DRILL_MCP_PROFILE,
            ),
            label='mcp validate profile render',
            required=True,
        ),
    ]


def run_step(
    *,
    root: Path,
    label: str,
    command: Sequence[str],
    timeout_seconds: int,
    required: bool,
    artifact_path: object = None,
    capture_report_json: bool = False,
) -> Dict[str, object]:
    """Run one drill step."""
    result = run_command(
        list(command),
        cwd=root,
        capture_output=True,
        check=False,
        timeout=max(1, int(timeout_seconds)),
    )
    stdout = command_stdout(result)
    stderr = command_stderr(result)
    payload = build_command_result_row(
        command,
        command_exit_code(result),
        stdout,
        stderr,
        static_fields={
            'label': label,
            'required': bool(required),
            'artifact_path': str(artifact_path or '').strip() or None,
        },
        max_tail_chars=1200,
    )
    payload_artifact_path = str(payload.get('artifact_path') or '').strip()
    if capture_report_json and payload_artifact_path:
        write_step_report(
            root,
            payload_artifact_path,
            payload,
            stdout=stdout,
            stderr=stderr,
        )
    return payload


def activation_contract_snapshot(root: Path) -> Dict[str, object]:
    """Return one lightweight activation-contract snapshot."""
    required_paths = {
        'root_agents': root / 'AGENTS.md',
        'rules_agents': root / 'rules' / 'agents' / 'agents.md',
        'skills_readme': root / 'skills' / 'README.md',
        'agent_manifest': root / 'docs' / '_meta' / 'agent_manifest.json',
        'changes_readme': root / 'openspec' / 'changes' / 'README.md',
        'mcp_readme': root / 'tools' / 'mcp' / 'README.md',
    }
    return {
        'ok': all(path.is_file() for path in required_paths.values()),
        'paths': {name: path.is_file() for name, path in required_paths.items()},
    }


def resolve_strict_openspec_command() -> List[str]:
    """Resolve the official OpenSpec CLI command for the current platform."""
    return resolve_openspec_command(strict_powershell_host=True)


def write_step_report(
    root: Path,
    rel_path: str,
    payload: Dict[str, object],
    *,
    stdout: str,
    stderr: str,
) -> None:
    """Persist one step result as a canonical JSON artifact."""
    report = dict(payload)
    report['stdout'] = stdout
    report['stderr'] = stderr
    stdout_json = parse_json_text(stdout)
    if stdout_json is not None:
        report['stdout_json'] = stdout_json
    write_json_mapping_output(root, rel_path, report)


def render_markdown(payload: Dict[str, object]) -> str:
    """Render one markdown drill summary."""
    summary = mapping_or_empty(payload.get('summary'))
    artifacts = mapping_or_empty(payload.get('artifacts'))
    activation = mapping_or_empty(payload.get('activation_contract'))
    bridge = mapping_or_empty(payload.get('spec_bridge_status'))
    steps = mapping_sequence(payload.get('steps'))
    lines = [
        '# OpenSpec Full-Chain Drill',
        '',
        '- Status: {}'.format(str(summary.get('status') or 'unknown')),
        '- Required failures: {}'.format(int_value(summary.get('required_failures'), default=0)),
        '- Steps: {}'.format(int_value(summary.get('steps'), default=0)),
        '',
        '## Artifacts',
        '',
        '- MCP smoke JSON: `{}`'.format(str(artifacts.get('mcp_smoke_json') or '')),
        '- Container MCP smoke JSON: `{}`'.format(
            str(artifacts.get('container_mcp_smoke_json') or '')
        ),
        '- Routing signals JSON: `{}`'.format(str(artifacts.get('routing_signals_json') or '')),
        '- Routing signals Markdown: `{}`'.format(
            str(artifacts.get('routing_signals_markdown') or '')
        ),
        '- Runtime contract JSON: `{}`'.format(str(artifacts.get('runtime_contract_json') or '')),
        '- Spec toolchain probe JSON: `{}`'.format(
            str(artifacts.get('spec_toolchain_probe_json') or '')
        ),
        '- Drill JSON: `{}`'.format(str(artifacts.get('drill_json') or '')),
        '- Drill Markdown: `{}`'.format(str(artifacts.get('drill_markdown') or '')),
        '',
        '## Activation Contract',
        '',
        '- Root activation healthy: {}'.format(bool(activation.get('ok'))),
    ]
    paths = mapping_or_empty(activation.get('paths'))
    for name, ok in sorted(paths.items()):
        lines.append(f'- {name}: {bool(ok)}')
    lines.extend(
        [
            '',
            '## Spec Bridge Status',
            '',
            '- Repo root: `{}`'.format(str(bridge.get('repo_root') or '')),
            '- Executables: `{}`'.format(
                json.dumps(bridge.get('executables', {}), ensure_ascii=True)
            ),
            '',
            '## Steps',
            '',
            '| Step | OK | Exit | Artifact |',
            '| --- | --- | --- | --- |',
        ]
    )
    for step in steps:
        lines.append(
            '| `{}` | {} | {} | `{}` |'.format(
                str(step.get('label') or ''),
                'yes' if bool(step.get('ok')) else 'no',
                int_value(step.get('exit_code'), default=0),
                str(step.get('artifact_path') or ''),
            )
        )
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _DrillArtifacts:
    """Artifact paths produced or referenced by one full-chain drill run."""

    output_json: str
    output_markdown: str
    mcp_smoke_json: str
    container_mcp_smoke_json: str
    routing_json: str
    routing_markdown: str
    runtime_contract_json: str
    probe_json: str


def _build_drill_report_payload(
    *,
    steps: Sequence[Dict[str, object]],
    activation_contract: Dict[str, object],
    artifacts: _DrillArtifacts,
    bridge_status: Dict[str, object],
) -> Dict[str, object]:
    return build_report_payload(
        {'schema_version': REPORT_SCHEMA_VERSION},
        static_fields={
            'summary': _build_drill_summary(
                steps=steps,
                activation_contract=activation_contract,
            ),
            'artifacts': _build_drill_artifacts(
                artifacts=artifacts,
            ),
            'activation_contract': dict(activation_contract),
            'spec_bridge_status': dict(bridge_status),
            'steps': [dict(step) for step in steps],
        },
        int_fields=('schema_version',),
    )


def _build_drill_summary(
    *,
    steps: Sequence[Dict[str, object]],
    activation_contract: Dict[str, object],
) -> Dict[str, object]:
    required_failures = [step for step in steps if bool(step['required']) and not bool(step['ok'])]
    overall_ok = not required_failures and bool(activation_contract.get('ok'))
    return {
        'status': 'pass' if overall_ok else 'blocked',
        'steps': len(steps),
        'required_failures': len(required_failures),
        'failed_labels': [str(step['label']) for step in steps if not bool(step['ok'])],
    }


def _build_drill_artifacts(
    *,
    artifacts: _DrillArtifacts,
) -> Dict[str, object]:
    return {
        'mcp_smoke_json': artifacts.mcp_smoke_json,
        'container_mcp_smoke_json': artifacts.container_mcp_smoke_json,
        'routing_signals_json': artifacts.routing_json,
        'routing_signals_markdown': artifacts.routing_markdown,
        'runtime_contract_json': artifacts.runtime_contract_json,
        'spec_toolchain_probe_json': artifacts.probe_json,
        'drill_json': str(artifacts.output_json),
        'drill_markdown': str(artifacts.output_markdown),
    }

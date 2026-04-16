#!/usr/bin/env python
"""Run one retained OpenSpec full-chain drill."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.servers.spec_native import spec_bridge_status
from di_effect_tooling.process.commands import resolve_openspec_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_FULL_CHAIN_DRILL_REPORT_MD
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ROUTING_SIGNALS_REPORT_MD
from di_effect_tooling.repo.openspec_artifact_defaults import openspec_mcp_smoke_named_report_json
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_routing_signals_named_report_json,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_runtime_contract_named_report_json,
)
from di_effect_tooling.repo.openspec_artifact_defaults import (
    openspec_toolchain_probe_named_report_json,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPORT_SCHEMA_VERSION = 2
DEFAULT_TIMEOUT_SECONDS = 120

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run retained OpenSpec full-chain drill.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    output_json: str = typer.Option(
        OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON,
        '--output-json',
        help='Machine-readable drill report path.',
    ),
    output_markdown: str = typer.Option(
        OPENSPEC_FULL_CHAIN_DRILL_REPORT_MD,
        '--output-markdown',
        help='Markdown drill report path.',
    ),
    timeout_seconds: int = typer.Option(
        DEFAULT_TIMEOUT_SECONDS,
        '--timeout-seconds',
        help='Per-command timeout in seconds.',
        min=1,
    ),
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue running steps after one required failure.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """CLI entrypoint."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        output_json=output_json,
        output_markdown=output_markdown,
        timeout_seconds=timeout_seconds,
        continue_on_failure=continue_on_failure,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the drill and write retained reports."""
    root = repo_root()
    bridge_snapshot = spec_bridge_status()
    mcp_smoke_json = openspec_mcp_smoke_named_report_json('full_chain')
    container_mcp_smoke_json = openspec_mcp_smoke_named_report_json('full_chain_container')
    routing_json = openspec_routing_signals_named_report_json('full_chain')
    routing_md = OPENSPEC_ROUTING_SIGNALS_REPORT_MD.replace('.md', '.full_chain.md')
    runtime_contract_json = openspec_runtime_contract_named_report_json('full_chain')
    probe_json = openspec_toolchain_probe_named_report_json('full_chain')

    try:
        step_definitions = _steps(
            bridge_snapshot=bridge_snapshot,
            routing_json=routing_json,
            routing_md=routing_md,
            mcp_smoke_json=mcp_smoke_json,
            container_mcp_smoke_json=container_mcp_smoke_json,
            runtime_contract_json=runtime_contract_json,
            probe_json=probe_json,
        )
    except RuntimeError as exc:
        emit_line(str(exc))
        return 1

    steps: List[Dict[str, object]] = []
    for step in step_definitions:
        result = _run_step(
            root=root,
            label=str(step['label']),
            command=step['command'],
            timeout_seconds=int(getattr(args, 'timeout_seconds', DEFAULT_TIMEOUT_SECONDS)),
            required=bool(step.get('required', True)),
            artifact_path=step.get('artifact_path'),
            capture_report_json=bool(step.get('capture_report_json', False)),
        )
        steps.append(result)
        if (
            bool(step.get('required', True))
            and not bool(result['ok'])
            and not bool(getattr(args, 'continue_on_failure', True))
        ):
            break

    activation_contract = _activation_contract_snapshot(root)
    required_failures = [step for step in steps if bool(step['required']) and not bool(step['ok'])]
    overall_ok = not required_failures and bool(activation_contract['ok'])
    payload = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': _utc_now(),
        'summary': {
            'status': 'pass' if overall_ok else 'blocked',
            'steps': len(steps),
            'required_failures': len(required_failures),
            'failed_labels': [str(step['label']) for step in steps if not bool(step['ok'])],
        },
        'artifacts': {
            'mcp_smoke_json': mcp_smoke_json,
            'container_mcp_smoke_json': container_mcp_smoke_json,
            'routing_signals_json': routing_json,
            'routing_signals_markdown': routing_md,
            'runtime_contract_json': runtime_contract_json,
            'spec_toolchain_probe_json': probe_json,
            'drill_json': str(getattr(args, 'output_json', OPENSPEC_FULL_CHAIN_DRILL_REPORT_JSON)),
            'drill_markdown': str(
                getattr(args, 'output_markdown', OPENSPEC_FULL_CHAIN_DRILL_REPORT_MD)
            ),
        },
        'activation_contract': activation_contract,
        'spec_bridge_status': bridge_snapshot,
        'steps': steps,
    }
    json_path = root / str(args.output_json)
    markdown_path = root / str(args.output_markdown)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_mapping(json_path, payload, ensure_parent=True)
    write_text(markdown_path, _render_markdown(payload), encoding='utf-8')
    emit_line(
        'OpenSpec full-chain drill: status={0} required_failures={1} json={2} markdown={3}'.format(
            payload['summary']['status'],
            payload['summary']['required_failures'],
            json_path,
            markdown_path,
        )
    )
    return 0 if overall_ok else 1


def _steps(
    *,
    bridge_snapshot: Dict[str, object],
    routing_json: str,
    routing_md: str,
    mcp_smoke_json: str,
    container_mcp_smoke_json: str,
    runtime_contract_json: str,
    probe_json: str,
) -> List[Dict[str, object]]:
    """Return ordered drill steps."""
    openspec_base = _resolve_openspec_command(bridge_snapshot=bridge_snapshot)
    return [
        {
            'label': 'openspec version',
            'command': [*openspec_base, '--version'],
            'required': True,
        },
        {
            'label': 'openspec list',
            'command': [*openspec_base, 'list', '--json'],
            'required': True,
        },
        {
            'label': 'openspec schema which',
            'command': [*openspec_base, 'schema', 'which', 'di-effect-spec-driven'],
            'required': True,
        },
        {
            'label': 'openspec schema validate',
            'command': [*openspec_base, 'schema', 'validate', 'di-effect-spec-driven'],
            'required': True,
        },
        {
            'label': 'openspec templates',
            'command': [
                *openspec_base,
                'templates',
                '--schema',
                'di-effect-spec-driven',
                '--json',
            ],
            'required': True,
        },
        {
            'label': 'openspec validate changes',
            'command': [*openspec_base, 'validate', '--changes'],
            'required': True,
        },
        {
            'label': 'openspec validate specs',
            'command': [*openspec_base, 'validate', '--specs'],
            'required': True,
        },
        {
            'label': 'check_openspec_change_completeness',
            'command': [sys.executable, '-m', 'scripts.checks.check_openspec_change_completeness'],
            'required': True,
        },
        {
            'label': 'check_spec_deltas',
            'command': [sys.executable, '-m', 'scripts.checks.check_spec_deltas'],
            'required': True,
        },
        {
            'label': 'check_openspec_capability_profiles',
            'command': [sys.executable, '-m', 'scripts.checks.check_openspec_capability_profiles'],
            'required': True,
        },
        {
            'label': 'check_agent_backend_contract',
            'command': [sys.executable, '-m', 'scripts.checks.check_agent_backend_contract'],
            'required': True,
        },
        {
            'label': 'check_openspec_taxonomy_overview',
            'command': [sys.executable, '-m', 'scripts.checks.check_openspec_taxonomy_overview'],
            'required': True,
        },
        {
            'label': 'generate_openspec_routing_signals',
            'command': [
                sys.executable,
                '-m',
                'scripts.maintenance.generate_openspec_routing_signals',
                '--output-json',
                routing_json,
                '--output-markdown',
                routing_md,
            ],
            'required': True,
            'artifact_path': routing_json,
        },
        {
            'label': 'mcp smoke openspec',
            'command': [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'smoke',
                '--servers',
                'openspec',
            ],
            'required': True,
            'artifact_path': mcp_smoke_json,
            'capture_report_json': True,
        },
        {
            'label': 'mcp smoke openspec (container)',
            'command': [
                sys.executable,
                '-m',
                'scripts.run.run_openspec_container_mcp_smoke',
                '--report-json',
                container_mcp_smoke_json,
            ],
            'required': False,
            'artifact_path': container_mcp_smoke_json,
        },
        {
            'label': 'check_agentic_toolchain_runtime',
            'command': [sys.executable, '-m', 'scripts.checks.check_agentic_toolchain_runtime'],
            'required': True,
            'artifact_path': runtime_contract_json,
            'capture_report_json': True,
        },
        {
            'label': 'run_spec_toolchain_probe',
            'command': [
                sys.executable,
                '-m',
                'scripts.run.run_spec_toolchain_probe',
                '--report-json',
                probe_json,
                '--continue-on-failure',
            ],
            'required': True,
            'artifact_path': probe_json,
        },
        {
            'label': 'mcp validate assembly',
            'command': [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'validate-assembly',
                '--json',
            ],
            'required': True,
        },
        {
            'label': 'mcp explain profile',
            'command': [
                sys.executable,
                '-m',
                'di_effect_tooling.mcp',
                'explain-profile',
                '--profile',
                'agentic-memory',
                '--json',
            ],
            'required': True,
        },
    ]


def _run_step(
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
    try:
        result = run_command(
            list(command),
            cwd=root,
            capture_output=True,
            check=False,
            timeout=max(1, int(timeout_seconds)),
        )
        exit_code = int(result.returncode)
        stdout = str(result.stdout or '')
        stderr = str(result.stderr or '')
    except OSError as exc:
        exit_code = 127
        stdout = ''
        stderr = str(exc)
    payload = {
        'label': label,
        'required': bool(required),
        'command': [str(part) for part in command],
        'exit_code': exit_code,
        'ok': exit_code == 0,
        'artifact_path': str(artifact_path or '').strip() or None,
        'stdout_tail': _tail(stdout),
        'stderr_tail': _tail(stderr),
    }
    if capture_report_json and payload['artifact_path']:
        _write_step_report(
            root, str(payload['artifact_path']), payload, stdout=stdout, stderr=stderr
        )
    return payload


def _activation_contract_snapshot(root: Path) -> Dict[str, object]:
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


def _resolve_openspec_command(*, bridge_snapshot: Optional[Dict[str, object]] = None) -> List[str]:
    """Resolve the official OpenSpec CLI command for the current platform."""
    try:
        return resolve_openspec_command(strict_powershell_host=True)
    except RuntimeError as exc:
        if 'OpenSpec CLI is not available' not in str(exc):
            raise
        executables = (
            bridge_snapshot.get('executables', {}) if isinstance(bridge_snapshot, dict) else {}
        )
        if isinstance(executables, dict):
            if bool(executables.get('openspec')):
                return ['openspec']
            if bool(executables.get('npx')):
                return ['npx', '--yes', '@fission-ai/openspec']
        return ['openspec']


def _tail(text: str, *, limit: int = 1200) -> str:
    """Return the trailing slice of a command output string."""
    normalized = str(text or '').strip()
    if len(normalized) <= limit:
        return normalized
    return normalized[-limit:]


def _write_step_report(
    root: Path,
    rel_path: str,
    payload: Dict[str, object],
    *,
    stdout: str,
    stderr: str,
) -> None:
    """Persist one step result as a canonical JSON artifact."""
    target = root / rel_path
    report = dict(payload)
    report['stdout'] = stdout
    report['stderr'] = stderr
    parsed_stdout = _try_parse_json(stdout)
    if parsed_stdout is not None:
        report['stdout_json'] = parsed_stdout
    write_json_mapping(target, report, ensure_parent=True)


def _try_parse_json(text: str) -> Optional[object]:
    """Parse JSON text when possible."""
    candidate = str(text or '').strip()
    if not candidate:
        return None
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render one markdown drill summary."""
    summary = payload.get('summary', {}) if isinstance(payload, dict) else {}
    artifacts = payload.get('artifacts', {}) if isinstance(payload, dict) else {}
    activation = payload.get('activation_contract', {}) if isinstance(payload, dict) else {}
    bridge = payload.get('spec_bridge_status', {}) if isinstance(payload, dict) else {}
    steps = payload.get('steps', []) if isinstance(payload, dict) else []
    lines = [
        '# OpenSpec Full-Chain Drill',
        '',
        '- Status: {0}'.format(str(summary.get('status') or 'unknown')),
        '- Required failures: {0}'.format(int(summary.get('required_failures', 0))),
        '- Steps: {0}'.format(int(summary.get('steps', 0))),
        '',
        '## Artifacts',
        '',
        '- MCP smoke JSON: `{0}`'.format(str(artifacts.get('mcp_smoke_json') or '')),
        '- Container MCP smoke JSON: `{0}`'.format(
            str(artifacts.get('container_mcp_smoke_json') or '')
        ),
        '- Routing signals JSON: `{0}`'.format(str(artifacts.get('routing_signals_json') or '')),
        '- Routing signals Markdown: `{0}`'.format(
            str(artifacts.get('routing_signals_markdown') or '')
        ),
        '- Runtime contract JSON: `{0}`'.format(str(artifacts.get('runtime_contract_json') or '')),
        '- Spec toolchain probe JSON: `{0}`'.format(
            str(artifacts.get('spec_toolchain_probe_json') or '')
        ),
        '- Drill JSON: `{0}`'.format(str(artifacts.get('drill_json') or '')),
        '- Drill Markdown: `{0}`'.format(str(artifacts.get('drill_markdown') or '')),
        '',
        '## Activation Contract',
        '',
        '- Root activation healthy: {0}'.format(bool(activation.get('ok'))),
    ]
    paths = activation.get('paths', {}) if isinstance(activation, dict) else {}
    if isinstance(paths, dict):
        for name, ok in sorted(paths.items()):
            lines.append('- {0}: {1}'.format(name, bool(ok)))
    lines.extend(
        [
            '',
            '## Spec Bridge Status',
            '',
            '- Repo root: `{0}`'.format(str(bridge.get('repo_root') or '')),
            '- Executables: `{0}`'.format(
                json.dumps(bridge.get('executables', {}), ensure_ascii=True)
            ),
            '',
            '## Steps',
            '',
            '| Step | OK | Exit | Artifact |',
            '| --- | --- | --- | --- |',
        ]
    )
    if isinstance(steps, list):
        for step in steps:
            if not isinstance(step, dict):
                continue
            lines.append(
                '| `{0}` | {1} | {2} | `{3}` |'.format(
                    str(step.get('label') or ''),
                    'yes' if bool(step.get('ok')) else 'no',
                    int(step.get('exit_code', 0)),
                    str(step.get('artifact_path') or ''),
                )
            )
    return '\n'.join(lines).rstrip() + '\n'


def _utc_now() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Module entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

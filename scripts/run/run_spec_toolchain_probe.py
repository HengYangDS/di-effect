#!/usr/bin/env python
"""Run OpenSpec CLI acceptance probe with triage output."""

# ============================================================================
# Imports
# ============================================================================

import os
import platform
import subprocess
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import resolve_local_openspec_command
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON,
)
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_REPORT = OPENSPEC_TOOLCHAIN_PROBE_REPORT_JSON
REPORT_SCHEMA_VERSION = 2
DEFAULT_COMMAND_TIMEOUT_SECONDS = 8

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Probe OpenSpec toolchain.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue probe even when one command fails.',
    ),
    report_json: str = typer.Option(
        DEFAULT_REPORT,
        '--report-json',
        help='Output JSON report path.',
    ),
    command_timeout_seconds: int = typer.Option(
        DEFAULT_COMMAND_TIMEOUT_SECONDS,
        '--command-timeout-seconds',
        help='Per-command timeout for each probe step.',
        min=1,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run toolchain probe and write JSON report."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        continue_on_failure=continue_on_failure,
        report_json=report_json,
        command_timeout_seconds=command_timeout_seconds,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute probe commands and write report."""
    root = repo_root()
    env = dict(os.environ)
    commands = _probe_commands()
    rows: List[Dict[str, object]] = []

    for row in commands:
        label = str(row['label'])
        required = bool(row.get('required', True))
        allowed_exit_codes = _safe_exit_codes(row.get('allowed_exit_codes'), default=[0])
        emit_line('Probe: {0}'.format(label))
        command_used, exit_code, stdout, stderr = _run_probe_command(
            row=row,
            cwd=root,
            env=env,
            command_timeout_seconds=int(
                getattr(args, 'command_timeout_seconds', DEFAULT_COMMAND_TIMEOUT_SECONDS)
            ),
        )
        ok = int(exit_code) in allowed_exit_codes
        failure_category = (
            'ok'
            if ok
            else _infer_failure_category(
                exit_code=int(exit_code),
                stdout=str(stdout or ''),
                stderr=str(stderr or ''),
            )
        )
        rows.append(
            {
                'label': label,
                'tool': _label_to_tool(label),
                'required': required,
                'command': command_used,
                'exit_code': int(exit_code),
                'allowed_exit_codes': list(allowed_exit_codes),
                'ok': bool(ok),
                'failure_category': failure_category,
                'remediation': []
                if ok
                else _build_step_remediation(label=label, category=failure_category),
                'stdout_tail': _tail(str(stdout or '')),
                'stderr_tail': _tail(str(stderr or '')),
            }
        )
        if not ok and required and not bool(args.continue_on_failure):
            break

    required_failures = [row for row in rows if bool(row['required']) and not bool(row['ok'])]
    optional_failures = [row for row in rows if not bool(row['required']) and not bool(row['ok'])]
    next_actions = _build_next_actions(rows)
    payload = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': _utc_now(),
        'summary': {
            'status': 'pass' if not required_failures else 'blocked',
            'steps': len(rows),
            'required_failures': len(required_failures),
            'optional_failures': len(optional_failures),
            'failed_labels': [str(row['label']) for row in rows if not bool(row['ok'])],
        },
        'diagnostics': {
            'repo_root': str(root),
            'python_executable': str(sys.executable),
            'python_version': str(sys.version.split()[0]),
            'platform': str(platform.platform()),
        },
        'next_actions': next_actions,
        'steps': rows,
    }
    report_path = root / str(args.report_json)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        report_path,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
    emit_line(
        'Spec toolchain probe: status={0} required_failures={1} optional_failures={2} report={3}'.format(
            payload['summary']['status'],
            payload['summary']['required_failures'],
            payload['summary']['optional_failures'],
            report_path,
        )
    )
    return 0 if not required_failures else 1


def _probe_commands() -> List[Dict[str, object]]:
    """Return probe command matrix."""
    return [
        {
            'label': 'openspec',
            'required': True,
            'command_candidates': _openspec_probe_command_candidates(),
        },
        {
            'label': 'repo spec delta check',
            'required': True,
            'allowed_exit_codes': [0, 1],
            'command': [sys.executable, '-m', 'scripts.checks.check_spec_deltas', '--help'],
        },
        {
            'label': 'repo taxonomy overview check',
            'required': True,
            'command': [
                sys.executable,
                '-m',
                'scripts.checks.check_openspec_taxonomy_overview',
                '--help',
            ],
        },
        {
            'label': 'repo routing signals generator',
            'required': True,
            'command': [
                sys.executable,
                '-m',
                'scripts.maintenance.generate_openspec_routing_signals',
                '--help',
            ],
        },
    ]


def _openspec_probe_command_candidates() -> List[List[str]]:
    """Return local-first OpenSpec probe command candidates."""
    candidates: List[List[str]] = []
    local_openspec = resolve_local_openspec_command()
    if local_openspec is not None:
        candidates.append([*local_openspec, '--help'])
    npx_openspec = resolve_npx_command(
        '@fission-ai/openspec',
        install_hint='Install Node.js/npm so npx is available on PATH.',
        required=False,
    )
    if npx_openspec is not None:
        candidates.append([*npx_openspec, '--help'])
    return candidates


def _label_to_tool(label: str) -> str:
    """Normalize probe label to tool name."""
    normalized = str(label).strip().lower()
    if normalized.startswith('openspec'):
        return 'openspec'
    if 'spec delta' in normalized:
        return 'repo_spec_deltas'
    if 'taxonomy overview' in normalized:
        return 'repo_taxonomy_overview'
    if 'routing signals' in normalized:
        return 'repo_routing_signals'
    return 'unknown'


def _infer_failure_category(*, exit_code: int, stdout: str, stderr: str) -> str:
    """Classify one failed probe result for actionable triage."""
    text = '{0}\n{1}'.format(stdout or '', stderr or '').lower()
    if exit_code == 127:
        return 'tool_unavailable'
    if (
        'is not recognized' in text
        or 'no such file or directory' in text
        or 'command not found' in text
        or 'not found' in text
    ):
        return 'tool_unavailable'
    if (
        'permission denied' in text
        or 'unauthorized' in text
        or 'forbidden' in text
        or 'access is denied' in text
    ):
        return 'permission_or_auth'
    if (
        'timeout' in text
        or 'timed out' in text
        or 'connection refused' in text
        or 'temporarily unavailable' in text
        or 'name resolution' in text
    ):
        return 'network_or_runtime'
    return 'command_failed'


def _build_step_remediation(*, label: str, category: str) -> List[str]:
    """Return recommended remediation commands for one failed step."""
    tool = _label_to_tool(label)
    suggestions: Dict[str, Dict[str, List[str]]] = {
        'openspec': {
            'tool_unavailable': [
                'Install OpenSpec CLI: npm install -g @fission-ai/openspec',
                'Fallback invocation: npx --yes @fission-ai/openspec --help',
            ],
            'permission_or_auth': [
                'Validate npm/npx execution policy and shell permissions, then rerun openspec --help',
            ],
            'network_or_runtime': [
                'Check npm registry/network reachability, then rerun npx --yes @fission-ai/openspec --help',
            ],
        },
        'repo_spec_deltas': {
            'tool_unavailable': [
                'Ensure project venv is active, then run python -m scripts.checks.check_spec_deltas --help',
            ],
        },
        'repo_taxonomy_overview': {
            'tool_unavailable': [
                'Ensure project venv is active, then run python -m scripts.checks.check_openspec_taxonomy_overview --help',
            ],
        },
        'repo_routing_signals': {
            'tool_unavailable': [
                'Ensure project venv is active, then run python -m scripts.maintenance.generate_openspec_routing_signals --help',
            ],
        },
    }
    default_suggestion = [
        'Rerun probe with command echo: python -m scripts.run.run_spec_toolchain_probe '
        '--report-json {0}'.format(OPENSPEC_TOOLCHAIN_PROBE_LIVE_REPORT_JSON),
    ]
    by_tool = suggestions.get(tool, {})
    if category in by_tool:
        return list(by_tool[category])
    if category == 'command_failed':
        return [
            'Inspect stdout/stderr tail in the probe report and rerun the failing command directly.',
        ]
    return default_suggestion


def _build_next_actions(rows: List[Dict[str, object]]) -> List[str]:
    """Collect unique remediation actions from failed rows."""
    ordered: List[str] = []
    for row in rows:
        if bool(row.get('ok', False)):
            continue
        remediations = row.get('remediation')
        if not isinstance(remediations, list):
            continue
        for item in remediations:
            value = str(item).strip()
            if value and value not in ordered:
                ordered.append(value)
    if ordered:
        return ordered
    return [
        'Toolchain probe is green. Keep this report as baseline evidence for OpenSpec CLI readiness.',
    ]


def _run_probe_command(
    *,
    row: Dict[str, object],
    cwd: Path,
    env: Dict[str, str],
    command_timeout_seconds: int,
) -> Sequence[object]:
    """Run one probe command with optional local-first fallbacks."""
    candidates_raw = row.get('command_candidates')
    candidates: List[List[str]] = []
    if isinstance(candidates_raw, list):
        for item in candidates_raw:
            if isinstance(item, list):
                candidates.append([str(part) for part in item if str(part).strip()])
    command = row.get('command')
    if isinstance(command, list):
        candidates.append([str(part) for part in command if str(part).strip()])
    if not candidates:
        return ([], 127, '', 'Missing probe command definition.')

    errors: List[str] = []
    for candidate in candidates:
        try:
            result = run_command(
                candidate,
                cwd=cwd,
                env=env,
                capture_output=True,
                check=False,
                timeout=max(1, int(command_timeout_seconds)),
            )
        except OSError as exc:
            errors.append('{0}: {1}'.format(' '.join(candidate), exc))
            continue
        except subprocess.TimeoutExpired:
            errors.append(
                '{0}: timed out after {1}s'.format(
                    ' '.join(candidate), int(command_timeout_seconds)
                )
            )
            continue
        return (
            candidate,
            int(result.returncode),
            str(result.stdout or ''),
            str(result.stderr or ''),
        )
    return (candidates[-1], 127, '', _tail('\n'.join(errors), max_lines=20))


def _safe_exit_codes(raw: object, *, default: List[int]) -> List[int]:
    """Parse allowed exit codes list."""
    if not isinstance(raw, list):
        return list(default)
    parsed: List[int] = []
    for item in raw:
        try:
            parsed.append(int(item))
        except (TypeError, ValueError):
            continue
    return parsed or list(default)


def _tail(text: str, *, max_lines: int = 40) -> str:
    """Return the tail of one text blob."""
    lines = str(text or '').splitlines()
    if len(lines) <= max_lines:
        return '\n'.join(lines)
    return '\n'.join(lines[-max_lines:])


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

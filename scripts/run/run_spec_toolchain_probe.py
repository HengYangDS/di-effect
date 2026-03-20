#!/usr/bin/env python
"""Run OpenSpec/SpecKit/SpecFact CLI acceptance probe with triage output."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import platform
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_REPORT = 'var/artifacts/specs/spec_toolchain_probe.json'
REPORT_SCHEMA_VERSION = 2

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Probe OpenSpec/SpecKit/SpecFact toolchain.', add_completion=False)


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
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run toolchain probe and write JSON report."""
    args = SimpleNamespace(
        continue_on_failure=continue_on_failure,
        report_json=report_json,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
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
    report_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + '\n',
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
            'label': 'openspec cli',
            'required': True,
            'command_candidates': [
                ['openspec', '--help'],
                ['openspec.cmd', '--help'],
                ['npx.cmd', '--yes', '@fission-ai/openspec', '--help'],
            ],
        },
        {
            'label': 'speckit specify cli',
            'required': True,
            'command_candidates': [
                ['specify', '--help'],
                [
                    'uvx',
                    '--from',
                    'git+https://github.com/github/spec-kit.git',
                    'specify',
                    '--help',
                ],
            ],
        },
        {
            'label': 'repo spec delta check',
            'required': True,
            'allowed_exit_codes': [0, 1],
            'command': [sys.executable, '-m', 'scripts.checks.check_spec_deltas', '--help'],
        },
        {
            'label': 'specfact adapter cli',
            'required': True,
            'command': [
                sys.executable,
                '-m',
                'scripts.maintenance.sync_specfact_drift_gitlab',
                '--help',
            ],
        },
    ]


def _label_to_tool(label: str) -> str:
    """Normalize probe label to tool name."""
    normalized = str(label).strip().lower()
    if normalized.startswith('openspec'):
        return 'openspec'
    if normalized.startswith('speckit') or 'specify' in normalized:
        return 'speckit'
    if 'specfact' in normalized:
        return 'specfact'
    if 'spec delta' in normalized:
        return 'repo_spec_deltas'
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
        'speckit': {
            'tool_unavailable': [
                'Use uvx fallback: uvx --from git+https://github.com/github/spec-kit.git specify --help',
                'Or install local binary and rerun specify --help',
            ],
            'permission_or_auth': [
                'Validate uv/uvx credentials and git access, then rerun the uvx specify command',
            ],
            'network_or_runtime': [
                'Check GitHub/network reachability for uvx source download, then rerun specify probe',
            ],
        },
        'repo_spec_deltas': {
            'tool_unavailable': [
                'Ensure project venv is active, then run python -m scripts.checks.check_spec_deltas --help',
            ],
        },
        'specfact': {
            'tool_unavailable': [
                'Ensure repository scripts are available, then run python -m scripts.maintenance.sync_specfact_drift_gitlab --help',
            ],
            'permission_or_auth': [
                'Validate GitLab and provider credentials before running specfact drift sync',
            ],
        },
    }
    default_suggestion = [
        'Rerun probe with command echo: python -m scripts.run.run_spec_toolchain_probe --report-json var/artifacts/specs/spec_toolchain_probe.live.json',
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
        'Toolchain probe is green. Keep this report as baseline evidence for OpenSpec/SpecKit/SpecFact CLI readiness.',
    ]


def _run_probe_command(
    *,
    row: Dict[str, object],
    cwd: Path,
    env: Dict[str, str],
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
            )
        except OSError as exc:
            errors.append('{0}: {1}'.format(' '.join(candidate), exc))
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

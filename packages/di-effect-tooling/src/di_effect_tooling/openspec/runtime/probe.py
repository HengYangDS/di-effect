"""OpenSpec toolchain probe runtime.

Responsibility: build and execute the OpenSpec toolchain probe matrix with actionable triage.
Usage: call `collect_probe_report(...)` from package CLI modules or focused runtime tests.
Boundary: local process execution and report assembly only; file writes and terminal output belong in sibling CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import platform
import subprocess
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.discovery import resolve_local_openspec_command
from di_effect_tooling.process.commands.discovery import resolve_npx_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.reporting import build_command_result_row
from di_effect_tooling.process.commands.results.reporting import tail_text
from di_effect_tooling.process.commands.rows import build_command_row
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.env.files import merge_process_env
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.workflow.opportunity.reporting import build_report_payload

# ============================================================================
# Types and Constants
# ============================================================================

REPORT_SCHEMA_VERSION = 2
DEFAULT_COMMAND_TIMEOUT_SECONDS = 8
TOOL_UNAVAILABLE_EXIT_CODE = 127

# ============================================================================
# Public API
# ============================================================================


def collect_probe_report(
    root: Path,
    *,
    continue_on_failure: bool,
    command_timeout_seconds: int,
    env: Optional[Dict[str, str]] = None,
) -> Dict[str, object]:
    """Execute the probe command matrix and return one JSON-ready payload."""
    environment = merge_process_env(env)
    rows: List[Dict[str, object]] = []

    for row in probe_commands():
        label = str(row['label'])
        required = bool(row.get('required', True))
        allowed_exit_codes = _safe_exit_codes(row.get('allowed_exit_codes'), default=[0])
        command_used, exit_code, stdout, stderr = run_probe_command(
            row=row,
            cwd=root,
            env=environment,
            command_timeout_seconds=command_timeout_seconds,
        )
        ok = int(exit_code) in allowed_exit_codes
        failure_category = (
            'ok'
            if ok
            else infer_failure_category(
                exit_code=int(exit_code),
                stdout=str(stdout or ''),
                stderr=str(stderr or ''),
            )
        )
        rows.append(
            build_command_result_row(
                command_used,
                exit_code,
                str(stdout or ''),
                str(stderr or ''),
                ok=bool(ok),
                static_fields={
                    'label': label,
                    'tool': label_to_tool(label),
                    'required': required,
                    'allowed_exit_codes': list(allowed_exit_codes),
                    'failure_category': failure_category,
                    'remediation': []
                    if ok
                    else build_step_remediation(label=label, category=failure_category),
                },
                max_tail_lines=40,
            )
        )
        if not ok and required and not continue_on_failure:
            break

    return _build_probe_report_payload(root=root, rows=rows)


def probe_commands() -> List[Dict[str, object]]:
    """Return the OpenSpec toolchain probe command matrix."""
    spec_delta_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas',
        '--help',
        python_executable=sys.executable,
    )
    taxonomy_check_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.openspec_spec.cli.taxonomy.check',
        '--help',
        python_executable=sys.executable,
    )
    return [
        {
            'label': 'openspec',
            'required': True,
            'command_candidates': openspec_probe_command_candidates(),
        },
        build_command_row(
            spec_delta_command,
            label='repo spec delta check',
            required=True,
            allowed_exit_codes=[0, 1],
        ),
        build_command_row(
            taxonomy_check_command,
            label='repo taxonomy overview check',
            required=True,
        ),
        build_command_row(
            build_required_command_plane_module_command(
                'di_effect_tooling.repo.openspec_spec.cli.routing.signals',
                '--help',
                python_executable=sys.executable,
            ),
            label='repo routing signals generator',
            required=True,
        ),
    ]


def openspec_probe_command_candidates() -> List[List[str]]:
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


def label_to_tool(label: str) -> str:
    """Normalize one probe label to a tool identifier."""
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


def infer_failure_category(*, exit_code: int, stdout: str, stderr: str) -> str:
    """Classify one failed probe result for actionable triage."""
    text = '{}\n{}'.format(stdout or '', stderr or '').lower()
    if exit_code == TOOL_UNAVAILABLE_EXIT_CODE:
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


def build_step_remediation(*, label: str, category: str) -> List[str]:
    """Return recommended remediation commands for one failed step."""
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
                'Ensure project venv is active, then run di-effect doctor '
                'repo openspec check spec-deltas --help',
            ],
        },
        'repo_taxonomy_overview': {
            'tool_unavailable': [
                'Ensure project venv is active, then run di-effect doctor '
                'repo openspec taxonomy check --help',
            ],
        },
        'repo_routing_signals': {
            'tool_unavailable': [
                'Ensure project venv is active, then run di-effect doctor '
                'repo openspec routing-signals --help',
            ],
        },
    }
    default_suggestion = [
        'Rerun probe with command echo: di-effect repo openspec check toolchain-probe '
        f'--report-json {OPENSPEC_ARTIFACTS.toolchain_probe.live_report_json}',
    ]
    by_tool = suggestions.get(label_to_tool(label), {})
    if category in by_tool:
        return list(by_tool[category])
    if category == 'command_failed':
        return [
            'Inspect stdout/stderr tail in the probe report and rerun the failing command directly.',
        ]
    return default_suggestion


def build_next_actions(rows: List[Dict[str, object]]) -> List[str]:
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


def run_probe_command(
    *,
    row: Dict[str, object],
    cwd: Path,
    env: Dict[str, str],
    command_timeout_seconds: int,
) -> Tuple[Sequence[str], int, str, str]:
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
        return ([], TOOL_UNAVAILABLE_EXIT_CODE, '', 'Missing probe command definition.')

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
            errors.append('{}: {}'.format(' '.join(candidate), exc))
            continue
        except subprocess.TimeoutExpired:
            errors.append(
                '{}: timed out after {}s'.format(' '.join(candidate), int(command_timeout_seconds))
            )
            continue
        return (
            candidate,
            command_exit_code(result),
            command_stdout(result),
            command_stderr(result),
        )
    return (
        candidates[-1],
        TOOL_UNAVAILABLE_EXIT_CODE,
        '',
        tail_text('\n'.join(errors), max_lines=20),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_probe_report_payload(
    *,
    root: Path,
    rows: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    return build_report_payload(
        {'schema_version': REPORT_SCHEMA_VERSION},
        static_fields={
            'summary': _build_probe_summary(rows),
            'diagnostics': _build_probe_diagnostics(root),
            'next_actions': build_next_actions(list(rows)),
            'steps': [dict(row) for row in rows],
        },
        int_fields=('schema_version',),
    )


def _build_probe_summary(rows: Sequence[Dict[str, object]]) -> Dict[str, object]:
    required_failures = [row for row in rows if bool(row['required']) and not bool(row['ok'])]
    optional_failures = [row for row in rows if not bool(row['required']) and not bool(row['ok'])]
    return {
        'status': 'pass' if not required_failures else 'blocked',
        'steps': len(rows),
        'required_failures': len(required_failures),
        'optional_failures': len(optional_failures),
        'failed_labels': [str(row['label']) for row in rows if not bool(row['ok'])],
    }


def _build_probe_diagnostics(root: Path) -> Dict[str, object]:
    return {
        'repo_root': str(root),
        'python_executable': str(sys.executable),
        'python_version': str(sys.version.split()[0]),
        'platform': str(platform.platform()),
    }


def _safe_exit_codes(raw: object, *, default: List[int]) -> List[int]:
    if not isinstance(raw, list):
        return list(default)
    parsed: List[int] = []
    for item in raw:
        try:
            parsed.append(int_value(item, default=0))
        except (TypeError, ValueError):
            continue
    return parsed or list(default)

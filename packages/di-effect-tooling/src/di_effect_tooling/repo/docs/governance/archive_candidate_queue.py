"""Package-owned archive-candidate queue CLI and runtime.

Responsibility: expose the canonical dry-run CLI, validate the planning
archive-candidate queue contract, and orchestrate optional gate commands.
Usage: invoke via `di-effect docs sync archive-candidate-queue`
or call `run(args)` from package tests/workflows.
Boundary: CLI binding plus repo-local doc checks and report writing only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from typing_extensions import Protocol

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.reporting import build_docs_command_result_row
from di_effect_tooling.docs.reporting import build_docs_report_payload
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.process.diagnostics import write_diagnostic_report
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_EmitFn = Callable[[str], None]
_CheckRow = Dict[str, object]
DEFAULT_REPORT_JSON = DOCS_ARTIFACTS.planning_archive_candidate_queue_dry_run_json
DEFAULTS = RuntimeNamespace(
    run_gates=True,
    continue_on_failure=True,
    report_json=DEFAULT_REPORT_JSON,
)

# ============================================================================
# Definition Support
# ============================================================================


class _ArchiveCandidateQueueArgs(Protocol):
    run_gates: object
    continue_on_failure: object
    report_json: object


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate planning/02 archive-candidate queue dry-run.',
    add_completion=False,
)


@app.command('run')
def command(
    ctx: typer.Context,
    run_gates: bool = typer.Option(
        DEFAULTS.run_gates,
        '--run-gates/--no-run-gates',
        help='Run doc/policy gates after structural checks.',
    ),
    continue_on_failure: bool = typer.Option(
        DEFAULTS.continue_on_failure,
        '--continue-on-failure/--fail-fast',
        help='Continue executing all checks even after one failure.',
    ),
    report_json: str = typer.Option(
        DEFAULTS.report_json,
        '--report-json',
        help='Output JSON report path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run archive queue dry-run checks and write a JSON report."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(
    args: _ArchiveCandidateQueueArgs,
    *,
    root: Optional[Path] = None,
    emit: _EmitFn = emit_line,
) -> int:
    """Run archive-candidate queue dry-run checks and write a JSON report."""
    base_root = root or repo_root()
    checks = _base_checks(base_root)
    if bool(args.run_gates):
        checks.extend(
            _run_gate_checks(
                base_root,
                continue_on_failure=bool(args.continue_on_failure),
                env=dict(apply_pythonpath(root=base_root)),
            )
        )

    failures = [row for row in checks if not bool(row.get('ok'))]
    payload = _build_payload(checks)
    summary = mapping_or_empty(payload.get('summary'))
    report = write_diagnostic_report(
        root=base_root,
        output_json=str(args.report_json),
        payload=payload,
        issues=failures,
    )
    emit(
        'planning archive-candidate queue dry-run: status={} failures={} report={}'.format(
            summary.get('status'),
            summary.get('failures'),
            report.output_path,
        )
    )
    return int(report.exit_code)


# ============================================================================
# Private Helpers
# ============================================================================


def _base_checks(root: Path) -> List[_CheckRow]:
    return [
        _check_file_tokens(
            label='queue playbook',
            path=root / QUEUE_DOC,
            required_tokens=_QUEUE_REQUIRED_TOKENS,
        ),
        _check_file_tokens(
            label='planning/02 index mapping',
            path=root / PLANNING_INDEX_PATH,
            required_tokens=_PLANNING_INDEX_REQUIRED_TOKENS,
        ),
        *_check_topic_metadata(root),
    ]


def _run_gate_checks(
    root: Path,
    *,
    continue_on_failure: bool,
    env: Dict[str, str],
) -> List[_CheckRow]:
    checks: List[_CheckRow] = []
    for label, command in _gate_commands():
        checks.append(
            _run_command_check(
                label=label,
                command=command,
                cwd=root,
                env=env,
            )
        )
        if not checks[-1]['ok'] and not continue_on_failure:
            break
    return checks


def _gate_commands() -> Tuple[Tuple[str, List[str]], ...]:
    return (
        ('doc checks fast', _build_docs_checks_fast_command()),
        (
            'policy fast changed-only',
            _build_policy_fast_changed_only_command(),
        ),
    )


def _check_topic_metadata(root: Path) -> List[_CheckRow]:
    return [
        _check_file_tokens(
            label=f'topic metadata: {Path(path).name}',
            path=root / path,
            required_tokens=_topic_required_tokens(archive_expected),
        )
        for path, archive_expected in TOPIC_FILES
    ]


def _topic_required_tokens(archive_expected: str) -> Tuple[str, ...]:
    return tuple(
        token.format(archive_expected=archive_expected) for token in _TOPIC_REQUIRED_TEMPLATES
    )


def _check_file_tokens(
    *,
    label: str,
    path: Path,
    required_tokens: Sequence[str],
) -> _CheckRow:
    tokens = list(required_tokens)
    if not path.exists():
        return {
            'label': label,
            'ok': False,
            'type': 'file_tokens',
            'path': path.as_posix(),
            'missing_tokens': tokens,
            'error': 'file_missing',
        }

    content = read_text(path, encoding='utf-8')
    missing_tokens = [token for token in tokens if token not in content]
    return {
        'label': label,
        'ok': not bool(missing_tokens),
        'type': 'file_tokens',
        'path': path.as_posix(),
        'missing_tokens': missing_tokens,
    }


def _run_command_check(
    *,
    label: str,
    command: List[str],
    cwd: Path,
    env: Dict[str, str],
) -> _CheckRow:
    if not command:
        return build_docs_command_result_row(
            command,
            127,
            '',
            'command unavailable',
            static_fields={'label': label, 'type': 'command'},
            max_tail_lines=40,
        )
    result = run_command(
        list(command),
        cwd=cwd,
        env=env,
        check=False,
        capture_output=True,
        encoding='utf-8',
    )
    return build_docs_command_result_row(
        command,
        command_exit_code(result),
        command_stdout(result),
        command_stderr(result),
        static_fields={'label': label, 'type': 'command'},
        max_tail_lines=40,
    )


def _build_docs_checks_fast_command() -> List[str]:
    return _build_public_command('docs.check.fast')


def _build_policy_fast_changed_only_command() -> List[str]:
    return _build_public_command('policy.run', '--mode', 'fast', '--working-tree-scope')


def _build_public_command(tool_id: str, *args: str) -> List[str]:
    return build_required_command_plane_tool_command(
        tool_id,
        *args,
        python_executable=sys.executable,
    )


def _build_payload(checks: Sequence[_CheckRow]) -> _CheckRow:
    failures = [row for row in checks if not bool(row.get('ok'))]
    return build_docs_report_payload(
        {},
        static_fields={
            'summary': {
                'status': 'pass' if not failures else 'blocked',
                'checks': len(checks),
                'failures': len(failures),
            },
            'checks': list(checks),
        },
    )


# ============================================================================
# Module State
# ============================================================================

QUEUE_DOC = 'docs/operations/blueprint/bp-015-p6-residue-archive-candidate-queue.md'
PLANNING_INDEX_PATH = 'docs/planning/02/README.md'
TOPIC_FILES = (
    (
        'docs/planning/00/archive/04-enterprise-agentic-full-picture-blueprint.md',
        'Yes',
    ),
    (
        'docs/planning/00/archive/07-enterprise-agentic-master-execution-plan.md',
        'Yes',
    ),
    (
        'docs/planning/00/archive/10-authority-lock-gitlab-single-master-plan.md',
        'Yes',
    ),
    (
        'docs/planning/00/archive/13-information-architecture-canonicalization-plan.md',
        'Yes',
    ),
)
_QUEUE_REQUIRED_TOKENS = (
    '## 2. Queue Scope',
    '## 3. Execution Batch Template',
    '## 5. Evidence and Rollback',
)
_PLANNING_INDEX_REQUIRED_TOKENS = (
    '## Current Authority Mapping (Wave-2)',
    *(Path(path).name for path, _archive_expected in TOPIC_FILES),
)
_TOPIC_REQUIRED_TEMPLATES = (
    '- **Current Authority**:',
    '- **Archive Candidate**: {archive_expected}',
    '## Archive Candidate Exit Conditions',
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)

#!/usr/bin/env python
"""Run planning/02 archive-candidate queue dry-run checks."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import (
    DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_JSON,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_REPORT = DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_JSON
QUEUE_DOC = 'docs/operations/blueprint/bp-015-p6-legacy-archive-candidate-queue.md'
PLANNING_INDEX_PATH = 'docs/planning/02/README.md'

TOPIC_FILES = [
    {
        'path': 'docs/planning/00/archive/04-enterprise-agentic-full-picture-blueprint.md',
        'archive_expected': 'Yes',
    },
    {
        'path': 'docs/planning/00/archive/07-enterprise-agentic-master-execution-plan.md',
        'archive_expected': 'Yes',
    },
    {
        'path': 'docs/planning/00/archive/10-authority-lock-gitlab-single-master-plan.md',
        'archive_expected': 'Yes',
    },
    {
        'path': 'docs/planning/00/archive/13-information-architecture-canonicalization-plan.md',
        'archive_expected': 'Yes',
    },
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate planning/02 archive-candidate queue dry-run.', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    run_gates: bool = typer.Option(
        True,
        '--run-gates/--no-run-gates',
        help='Run doc/policy gates after structural checks.',
    ),
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--fail-fast',
        help='Continue executing all checks even after one failure.',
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
    """Run archive queue dry-run checks and write a JSON report."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        run_gates=run_gates,
        continue_on_failure=continue_on_failure,
        report_json=report_json,
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run dry-run checks and emit structured report."""
    root = repo_root()
    env = dict(os.environ)
    checks: List[Dict[str, object]] = []

    checks.append(_check_queue_doc(root))
    checks.append(_check_planning_index_mapping(root))
    checks.extend(_check_topic_metadata(root))

    if bool(args.run_gates):
        gate_commands = [
            ('doc checks fast', [sys.executable, '-m', 'scripts.run.run_doc_checks_fast']),
            (
                'policy fast changed-only',
                [
                    sys.executable,
                    '-m',
                    'scripts.run.run_policy',
                    '--mode',
                    'fast',
                    '--changed-only',
                ],
            ),
        ]
        for label, command in gate_commands:
            checks.append(
                _run_command_check(
                    label=label,
                    command=command,
                    cwd=root,
                    env=env,
                )
            )
            if not checks[-1]['ok'] and not bool(args.continue_on_failure):
                break

    failures = [row for row in checks if not bool(row.get('ok'))]
    payload = {
        'generated_at': _utc_now(),
        'summary': {
            'status': 'pass' if not failures else 'blocked',
            'checks': len(checks),
            'failures': len(failures),
        },
        'checks': checks,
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
        'planning archive-candidate queue dry-run: status={0} failures={1} report={2}'.format(
            payload['summary']['status'],
            payload['summary']['failures'],
            report_path,
        )
    )
    return 0 if not failures else 1


def _check_queue_doc(root: Path) -> Dict[str, object]:
    """Ensure queue playbook exists and contains key sections."""
    path = root / QUEUE_DOC
    required_tokens = [
        '## 2. 队列范围',
        '## 3. 执行批次模板',
        '## 5. Evidence 与回滚',
    ]
    return _check_file_tokens(
        label='queue playbook',
        path=path,
        required_tokens=required_tokens,
    )


def _check_planning_index_mapping(root: Path) -> Dict[str, object]:
    """Ensure planning/02 index includes Wave-2 mapping table rows."""
    path = root / PLANNING_INDEX_PATH
    required_tokens = [
        '## Current Authority Mapping (Wave-2)',
        '04-enterprise-agentic-full-picture-blueprint.md',
        '07-enterprise-agentic-master-execution-plan.md',
        '10-authority-lock-gitlab-single-master-plan.md',
        '13-information-architecture-canonicalization-plan.md',
    ]
    return _check_file_tokens(
        label='planning/02 index mapping',
        path=path,
        required_tokens=required_tokens,
    )


def _check_topic_metadata(root: Path) -> List[Dict[str, object]]:
    """Ensure topic files contain authority/archive metadata and exit conditions."""
    rows: List[Dict[str, object]] = []
    for item in TOPIC_FILES:
        path = root / str(item['path'])
        archive_expected = str(item['archive_expected'])
        required_tokens = [
            '- **Current Authority**:',
            '- **Archive Candidate**: {0}'.format(archive_expected),
            '## Archive Candidate Exit Conditions',
        ]
        rows.append(
            _check_file_tokens(
                label='topic metadata: {0}'.format(path.name),
                path=path,
                required_tokens=required_tokens,
            )
        )
    return rows


def _check_file_tokens(*, label: str, path: Path, required_tokens: List[str]) -> Dict[str, object]:
    """Validate one file exists and contains all required tokens."""
    if not path.exists():
        return {
            'label': label,
            'ok': False,
            'type': 'file_tokens',
            'path': path.as_posix(),
            'missing_tokens': required_tokens,
            'error': 'file_missing',
        }

    content = read_text(path, encoding='utf-8')
    missing_tokens = [token for token in required_tokens if token not in content]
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
) -> Dict[str, object]:
    """Run one command and return structured result."""
    result = run_command(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        check=False,
    )
    return {
        'label': label,
        'ok': int(result.returncode) == 0,
        'type': 'command',
        'command': command,
        'exit_code': int(result.returncode),
        'stdout_tail': _tail(str(result.stdout or '')),
        'stderr_tail': _tail(str(result.stderr or '')),
    }


def _tail(text: str, *, max_lines: int = 40) -> str:
    """Return last max_lines lines from text."""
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

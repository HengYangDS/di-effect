"""Mutation test runtime.

Responsibility: execute the canonical mutmut workflow after CLI parsing.
Usage: call ``run(args)`` from stable script wrappers and focused package tests.
Boundary: evidence lifecycle and mutmut command orchestration only; CLI parsing stays in wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.repo.env.files import merge_process_env
from di_effect_tooling.repo.layout.packages import CORE_PACKAGE
from di_effect_tooling.repo.paths.packages import package_module_path
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_RUNNER = build_command_plane_tool_text(
    'test.run',
    '--fast',
    '--skip-registry-sync',
    '--no-env-file',
    '--pytest-args',
    'tests/unit/di_effect_core',
)
DEFAULTS = RuntimeNamespace(
    paths=None,
    runner=None,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace, *, root: Optional[Path] = None) -> int:
    """Execute mutation tests with one prepared argument object."""
    validate_evidence_options(
        cast(Optional[str], args.evidence_dir),
        cast(Optional[str], args.evidence_tag),
    )
    base_root = root or repo_root()
    evidence = EvidenceSession.from_args(
        root=base_root,
        args=args,
        log_name='mutation-tests.log',
        metadata={'tool': 'test.mutation'},
    )
    extra: Dict[str, object] = {}
    exit_code = 1

    try:
        mutmut = require_executable('mutmut', install_hint='Install it with: pip install mutmut')
        if not mutmut:
            evidence.emit('mutmut is not installed. Install it with: pip install mutmut')
            extra['reason'] = 'mutmut_missing'
            return exit_code

        paths = resolve_paths(args, root=base_root, evidence=evidence)
        runner = resolve_runner(args, evidence=evidence)
        evidence.emit(f'paths={",".join(paths)}')
        evidence.emit(f'runner={runner}')
        exit_code = run_labeled_command(
            'Running mutation tests',
            build_command(
                executable=mutmut,
                paths=paths,
                runner=runner,
                remainder=getattr(args, 'remainder', ()),
            ),
            cwd=base_root,
            env=merge_process_env(defaults={'PYTHONDONTWRITEBYTECODE': '1'}),
            emit=evidence.emit,
            execute=make_evidence_execute(evidence),
            emit_failure=False,
        )
    finally:
        finalize_evidence_run(
            evidence,
            'mutation_tests',
            exit_code=exit_code,
            extra=extra or None,
        )
    return exit_code


def resolve_paths(
    args: RuntimeNamespace,
    *,
    root: Path,
    evidence: EvidenceSession,
) -> List[str]:
    """Return explicit or default mutation target paths."""
    values = [str(value) for value in (getattr(args, 'paths', None) or [])]
    if values:
        return values
    if evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='mutation paths not provided',
            decision=f'use {CORE_PACKAGE} default path',
            alternatives=['explicit --paths'],
            reason='run baseline mutation scope without manual input',
        )
    return [str(package_module_path(CORE_PACKAGE, root))]


def resolve_runner(
    args: RuntimeNamespace,
    *,
    evidence: EvidenceSession,
) -> str:
    """Return the explicit or default mutmut runner command."""
    runner = str(getattr(args, 'runner', '') or '').strip()
    if runner:
        return runner
    if evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='mutation runner not provided',
            decision='use default fast core test runner',
            alternatives=['explicit --runner'],
            reason='ensure a stable mutation runner without manual input',
        )
    return DEFAULT_RUNNER


def build_command(
    *,
    executable: str,
    paths: Sequence[str],
    runner: str,
    remainder: Sequence[str],
) -> List[str]:
    """Build the canonical mutmut command."""
    command = [executable, 'run']
    for path in paths:
        command.extend(['--paths-to-mutate', str(path)])
    command.extend(['--runner', runner])
    command.extend(str(token) for token in remainder)
    return command

"""Advisory quality audit runtime.

Responsibility: execute advisory quality audits around the shared CI tool catalog.
Usage: call ``run(args)`` from stable script wrappers and focused package tests.
Boundary: advisory command planning and execution only; CLI parsing stays in wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.contracts.quality_advisory as quality_advisory_policy
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.argv import (
    build_module_command as build_python_module_command,
)
from di_effect_tooling.repo.ci.advisory import plan_external_quality_tool_audits
from di_effect_tooling.repo.policy.contracts.root_guidance import ROOT_GUIDANCE_DOC_TARGETS
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

_AuditPlanRow = Tuple[str, List[str], str]
_EmitFn = Callable[[str], None]
DEFAULTS: object

# ============================================================================
# Public API
# ============================================================================


def get_defaults() -> RuntimeNamespace:
    """Return current advisory runtime defaults."""
    return RuntimeNamespace(
        warn_only=True,
        diff_coverage_json=quality_advisory_policy.QUALITY_ADVISORY_DIFF_COVERAGE_JSON,
    )


def build_module_command(module: str, *args: str) -> List[str]:
    """Build a module command using the active interpreter for this surface."""
    return build_python_module_command(
        module,
        *args,
        python_executable=sys.executable,
    )


def run(
    args: RuntimeNamespace,
    *,
    root: Optional[Path] = None,
    emit: _EmitFn = emit_line,
) -> int:
    """Execute advisory audits and honor warn-only vs strict mode."""
    base_root = root or repo_root()
    failures: List[Tuple[str, int]] = []

    for label, command, failure_name in _advisory_audits(
        base_root,
        diff_coverage_json=str(args.diff_coverage_json),
        emit=emit,
    ):
        exit_code = run_labeled_command(label, command, cwd=base_root)
        if exit_code != 0:
            failures.append((failure_name, exit_code))

    for label, command, failure_name in optional_external_audits(base_root, emit=emit):
        exit_code = run_labeled_command(label, command, cwd=base_root)
        if exit_code != 0:
            failures.append((failure_name, exit_code))

    if not failures:
        emit('Advisory quality audits passed.')
        return 0
    emit('Advisory quality audits reported findings:')
    for name, exit_code in failures:
        emit(f'- {name}: exit={exit_code}')
    if bool(args.warn_only):
        emit('warn-only enabled; advisory findings are non-blocking.')
        return 0
    return 1


def optional_external_audits(root: Path, *, emit: _EmitFn = emit_line) -> List[_AuditPlanRow]:
    """Return optional mature-tool advisory audits and emit skip messages."""
    audits, skipped = plan_external_quality_tool_audits(root)
    for message in skipped:
        emit(message)
    return audits


def root_doc_advisory_audits() -> List[_AuditPlanRow]:
    """Return targeted governance audits for shared root guidance docs."""
    targets = list(ROOT_GUIDANCE_DOC_TARGETS)
    return [
        (
            'Advisory: root doc contracts',
            build_docs_governance_check_command('contracts', *targets),
            'root_doc_contracts',
        ),
        (
            'Advisory: root doc path guidance',
            build_docs_governance_check_command('path-guidance', *targets),
            'root_doc_path_guidance',
        ),
    ]


# ============================================================================
# Private Helpers
# ============================================================================


def __getattr__(name: str) -> object:
    """Lazily expose advisory runtime defaults."""
    if name == 'DEFAULTS':
        return get_defaults()
    msg = f'module {__name__!r} has no attribute {name!r}'
    raise AttributeError(msg)


def _advisory_audits(
    root: Path,
    *,
    diff_coverage_json: str,
    emit: _EmitFn,
) -> Sequence[_AuditPlanRow]:
    audits: List[_AuditPlanRow] = [
        (
            'Advisory: commit message convention',
            _required_tool_command('repo.branch.commit-messages'),
            'commit_messages',
        ),
        *(_diff_coverage_audit(root, diff_coverage_json=diff_coverage_json, emit=emit) or []),
        (
            'Advisory: root section headers',
            build_repo_governance_check_command(
                'sections',
                '--check',
                '--warn-only',
                '--profile',
                'root-critical',
            ),
            'section_headers',
        ),
        *root_doc_advisory_audits(),
    ]
    return audits


def _diff_coverage_audit(
    root: Path,
    *,
    diff_coverage_json: str,
    emit: _EmitFn,
) -> List[_AuditPlanRow]:
    coverage_path = Path(diff_coverage_json)
    if not coverage_path.is_absolute():
        coverage_path = root / coverage_path
    if not coverage_path.exists():
        emit(f'Advisory: diff coverage skipped (coverage JSON missing: {coverage_path})')
        return []
    return [
        (
            'Advisory: diff coverage',
            _required_tool_command(
                'repo.check.quality.diff-coverage',
                '--coverage-json',
                coverage_path.as_posix(),
            ),
            'diff_coverage',
        )
    ]


def _required_tool_command(tool_id: str, *args: str) -> List[str]:
    return build_required_command_plane_tool_command(
        tool_id,
        *args,
        python_executable=sys.executable,
    )

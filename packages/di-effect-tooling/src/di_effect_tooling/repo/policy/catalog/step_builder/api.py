"""Policy step-builder API for run_policy.

Responsibility: build policy-step payloads for the run-policy execution surface.
Usage: import from policy CLI orchestration when resolving the concrete step list.
Boundary: step assembly only; no direct process execution or terminal control.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

import di_effect_tooling.repo.policy.model.constants as policy_constants
import di_effect_tooling.repo.policy.scope.targets as policy_targets
import di_effect_tooling.repo.policy.scope.text_targets as policy_text_targets
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStep
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_module_command
from di_effect_tooling.repo.policy.catalog.registry.steps import build_policy_step
from di_effect_tooling.repo.policy.catalog.slices.assembly import _build_base_steps
from di_effect_tooling.repo.python.target_files import write_scoped_targets_file

from . import python as policy_python_steps
from .context import _build_policy_step_context
from .request import _PolicyStepBuildRequest
from .request import _resolve_policy_step_request

# ============================================================================
# Private Helpers
# ============================================================================


def _policy_steps(
    *args: object,
    request: _PolicyStepBuildRequest | None = None,
    **kwargs: object,
) -> list[PolicyStep]:
    return _build_policy_steps(
        _resolve_policy_step_request(args=args, request=request, kwargs=kwargs)
    )


def _build_policy_steps(request: _PolicyStepBuildRequest) -> list[PolicyStep]:
    context = _build_policy_step_context(request)
    steps = _build_base_steps(context)
    if not bool(context['doc_checks_enabled']):
        _disable_doc_steps(steps)
    _append_ruff_steps(steps, request)
    _append_python_quality_steps(steps, request)
    if (
        request.policy_mode == policy_constants.POLICY_MODE_LOCAL
        and request.changed_only
        and request.changed_files is not None
    ):
        _apply_local_overrides(steps)
    return steps


def _disable_doc_steps(steps: list[PolicyStep]) -> None:
    doc_labels = {
        'Check doc naming',
        'Check doc filename casing',
        'Check doc path guidance',
        'Check doc placeholders',
        'Check Mermaid label length',
        'Check doc anchors',
        'Check doc registry',
        'Check doc relation integrity',
        'Check docs toctree',
        'Check ADR metadata',
        'Check ADR code links',
        'Check DEC metadata',
        'Check DEC implementation links',
        'Check decision integrity',
        'Check decision conflicts',
        'Check decision version guard',
        'Check decision artifacts',
        'Check decision family symmetry',
        'Check decision boundary',
        'Report decision staleness',
        'Report decision drift radar',
        'Report decision spot check',
        'Check superseded ADR references',
        'Check markdown line breaks',
        'Check compact metric lines',
        'Check markdown format (mdformat)',
        'Check markdown math formulas',
        'Check markdown reference labels',
        'Check markdown format',
        'Check markdown structure',
        'Check markdown lint',
        'Check Mermaid render',
        'Check Sphinx Mermaid artifacts',
        'Run full doc checks',
        'Check SSOT metadata',
        'Check version history',
        'Check language boundaries in repository docs',
        'Check design doc counts',
    }
    for step in steps:
        if step['label'] in doc_labels:
            step['disabled'] = True


def _append_ruff_steps(steps: list[PolicyStep], request: _PolicyStepBuildRequest) -> None:
    ruff_targets = policy_targets._collect_ruff_targets(
        request.root,
        request.changed_files,
        request.flags,
    )
    if sys.version_info < (3, 7) or not ruff_targets:
        return

    ruff_format_command = build_policy_module_command(
        'di_effect_tooling.python.cli.ruff',
        'format',
        '--check',
    )
    ruff_lint_command = build_policy_module_command(
        'di_effect_tooling.python.cli.ruff',
        'check',
    )
    if policy_text_targets.should_inline_targets(ruff_targets):
        ruff_format_command.extend(ruff_targets)
        ruff_lint_command.extend(ruff_targets)
    else:
        target_file = write_scoped_targets_file(request.root, label='ruff', targets=ruff_targets)
        emit_line(
            f'Ruff targets too long for inline args; wrote scoped target file {target_file.as_posix()}.'
        )
        ruff_format_command.extend(['--targets-file', target_file.as_posix()])
        ruff_lint_command.extend(['--targets-file', target_file.as_posix()])
    steps.extend(
        [
            build_policy_step(
                'Check ruff format',
                ruff_format_command,
                requires=['python', 'pyproject'],
            ),
            build_policy_step(
                'Check ruff lint',
                ruff_lint_command,
                requires=['python', 'pyproject'],
            ),
        ]
    )


def _append_python_quality_steps(
    steps: list[PolicyStep],
    request: _PolicyStepBuildRequest,
) -> None:
    policy_python_steps._append_pydoclint_step(
        steps,
        root=request.root,
        changed_only=request.changed_only,
        changed_files=request.changed_files,
    )
    policy_python_steps._append_import_style_step(
        steps,
        root=request.root,
        changed_only=request.changed_only,
        changed_files=request.changed_files,
    )
    policy_python_steps._append_public_import_contracts_step(
        steps,
        root=request.root,
        changed_only=request.changed_only,
        changed_files=request.changed_files,
    )
    policy_python_steps._append_docstr_coverage_step(
        steps,
        root=request.root,
        changed_only=request.changed_only,
        changed_files=request.changed_files,
    )
    policy_python_steps._append_mypy_step(
        steps,
        root=request.root,
        changed_files=request.changed_files,
        mypy_changed_only=request.mypy_changed_only,
    )
    policy_python_steps._append_ty_step(
        steps,
        root=request.root,
        changed_files=request.changed_files,
        ty_changed_only=request.ty_changed_only,
    )


def _apply_local_overrides(steps: list[PolicyStep]) -> None:
    overrides: dict[str, list[str]] = {
        'Check IDE settings': ['idea', 'ide_config'],
        'Check config layout': ['config'],
    }
    for step in steps:
        label = step.get('label')
        if not isinstance(label, str):
            continue
        requires = overrides.get(label)
        if not requires:
            continue
        step['requires'] = requires

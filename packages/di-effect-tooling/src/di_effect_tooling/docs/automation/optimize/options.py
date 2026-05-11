"""Docs auto-optimization option normalization."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


@frozen
class AutoOptimizationOptions:
    """Resolved options for one docs auto-optimization cycle."""

    paths: Tuple[Path, ...]
    base: Optional[str]
    head: Optional[str]
    apply: bool
    checks: bool
    lint_checks: bool
    optimize_markdown: bool
    optimize_mermaid: bool
    run_workflow: bool
    workflow_skip_likec4: bool
    compare_cache: bool
    max_warnings: int
    max_workflow_seconds: Optional[float]
    fallback_full_scope: bool
    fail_on_unfixed: bool
    report_path: str


def resolve_auto_optimization_options(args: DynamicValue) -> AutoOptimizationOptions:
    """Validate and normalize CLI args into immutable runtime options."""
    for field in _REQUIRED_FIELDS:
        if not hasattr(args, field):
            message = f'missing required field: {field}'
            raise TypeError(message)
    for field in _BOOL_FIELDS:
        if not isinstance(getattr(args, field), bool):
            message = f'{field} must be bool'
            raise TypeError(message)
    max_warnings = args.max_warnings
    if not isinstance(max_warnings, int):
        raise TypeError('max_warnings must be int')
    max_workflow_seconds = args.max_workflow_seconds
    if max_workflow_seconds is not None and not isinstance(max_workflow_seconds, (int, float)):
        raise TypeError('max_workflow_seconds must be float or None')
    return AutoOptimizationOptions(
        paths=tuple(Path(path) for path in args.paths),
        base=args.base,
        head=args.head,
        apply=args.apply,
        checks=args.checks,
        lint_checks=args.lint_checks,
        optimize_markdown=args.optimize_markdown,
        optimize_mermaid=args.optimize_mermaid,
        run_workflow=args.run_workflow,
        workflow_skip_likec4=args.workflow_skip_likec4,
        compare_cache=args.compare_cache,
        max_warnings=max_warnings,
        max_workflow_seconds=None if max_workflow_seconds is None else float(max_workflow_seconds),
        fallback_full_scope=args.fallback_full_scope,
        fail_on_unfixed=args.fail_on_unfixed,
        report_path=str(args.report_path),
    )


# ============================================================================
# Module State
# ============================================================================

_REQUIRED_FIELDS = (
    'paths',
    'base',
    'head',
    'apply',
    'checks',
    'lint_checks',
    'optimize_markdown',
    'optimize_mermaid',
    'run_workflow',
    'workflow_skip_likec4',
    'compare_cache',
    'max_warnings',
    'max_workflow_seconds',
    'fallback_full_scope',
    'fail_on_unfixed',
    'report_path',
)
_BOOL_FIELDS = (
    'apply',
    'checks',
    'lint_checks',
    'optimize_markdown',
    'optimize_mermaid',
    'run_workflow',
    'workflow_skip_likec4',
    'compare_cache',
    'fallback_full_scope',
    'fail_on_unfixed',
)

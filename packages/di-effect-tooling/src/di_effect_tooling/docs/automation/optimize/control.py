"""Docs auto-optimization control runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Sequence

from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.docs.automation.optimize.options import AutoOptimizationOptions
from di_effect_tooling.docs.automation.optimize.planning import CommandSpec
from di_effect_tooling.docs.automation.optimize.planning import build_action_specs
from di_effect_tooling.docs.automation.optimize.planning import build_check_specs
from di_effect_tooling.docs.automation.optimize.planning import count_remaining_opportunities
from di_effect_tooling.docs.automation.optimize.scope import resolve_scope
from di_effect_tooling.docs.automation.optimize.signals import analyze_scope
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Public API
# ============================================================================


def run_auto_optimization(root: Path, *, options: AutoOptimizationOptions) -> Dict[str, object]:
    """Run one docs auto-optimization cycle and write its JSON report."""
    scope = resolve_scope(
        root=root,
        explicit_paths=options.paths,
        base=options.base,
        head=options.head,
        fallback_full_scope=options.fallback_full_scope,
    )
    if scope is None:
        return {'exit_code': 1, 'messages': ['Unable to resolve markdown scope from git diff.']}
    if not scope:
        payload: Dict[str, object] = {
            'generated_at': utc_now(),
            'scope_files': [],
            'summary': {'status': 'skipped', 'reason': 'empty_scope'},
        }
        _write_report(root, Path(options.report_path), payload)
        return {
            'exit_code': 0,
            'messages': ['No markdown files selected for auto optimization.'],
            'payload': payload,
        }
    rel_scope = [path.relative_to(root).as_posix() for path in scope]
    cycle = execute_opportunity_cycle(
        root=root,
        scope=scope,
        detector=analyze_scope,
        build_actions=lambda detected: build_action_specs(
            detected=detected,
            options=options,
            rel_scope=rel_scope,
        ),
        build_checks=lambda detected: build_check_specs(
            detected=detected,
            options=options,
            rel_scope=rel_scope,
        ),
        count_remaining=count_remaining_opportunities,
        apply=options.apply,
        checks=options.checks,
        fail_on_unfixed=options.fail_on_unfixed,
    )
    payload = {
        'generated_at': utc_now(),
        'scope_files': rel_scope,
        'options': _options_payload(options),
        'detected_before': cycle['detected_before'],
        'detected_after': cycle['detected_after'],
        'actions': cycle['actions'],
        'checks_run': cycle['checks_run'],
        'summary': cycle['summary'],
    }
    report = _write_report(root, Path(options.report_path), payload)
    summary = mapping_or_empty(payload.get('summary'))
    remaining = int_value(summary.get('remaining_opportunities'), default=0)
    messages = [
        f'Docs auto optimization scope: {len(scope)} file(s).',
        f'Docs auto optimization report: {report}',
    ]
    if remaining > 0:
        messages.append(f'Remaining opportunities: {remaining}')
    return {
        'exit_code': int_value(summary.get('exit_code'), default=0),
        'messages': messages,
        'payload': payload,
    }


def execute_opportunity_cycle(
    *,
    root: Path,
    scope: Sequence[Path],
    detector: Callable[..., Dict[str, object]],
    build_actions: Callable[[Dict[str, object]], Sequence[CommandSpec]],
    build_checks: Callable[[Dict[str, object]], Sequence[CommandSpec]],
    count_remaining: Callable[[Dict[str, object]], int],
    apply: bool,
    checks: bool,
    fail_on_unfixed: bool,
) -> Dict[str, object]:
    """Execute a detect/action/check/detect opportunity cycle."""
    detected_before = detector(scope=list(scope), root=root)
    action_records: List[Dict[str, object]] = []
    if apply:
        for spec in build_actions(detected_before):
            code = run_labeled_command(spec.label, spec.command, cwd=root)
            action_records.append({'label': spec.label, 'command': spec.command, 'exit_code': code})
            if code != 0:
                return _cycle_payload(
                    detected_before=detected_before,
                    detected_after=detected_before,
                    actions=action_records,
                    checks_run=[],
                    remaining=count_remaining(detected_before),
                    exit_code=code,
                    status='failed',
                )
    detected_after = detector(scope=list(scope), root=root)
    check_records: List[Dict[str, object]] = []
    if checks:
        for spec in build_checks(detected_after):
            code = run_labeled_command(spec.label, spec.command, cwd=root)
            check_records.append({'label': spec.label, 'command': spec.command, 'exit_code': code})
            if code != 0:
                remaining = count_remaining(detected_after)
                return _cycle_payload(
                    detected_before=detected_before,
                    detected_after=detected_after,
                    actions=action_records,
                    checks_run=check_records,
                    remaining=remaining,
                    exit_code=code,
                    status='failed',
                )
    remaining = count_remaining(detected_after)
    exit_code = 1 if fail_on_unfixed and remaining > 0 else 0
    return _cycle_payload(
        detected_before=detected_before,
        detected_after=detected_after,
        actions=action_records,
        checks_run=check_records,
        remaining=remaining,
        exit_code=exit_code,
        status='failed' if exit_code else 'passed',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _cycle_payload(
    *,
    detected_before: Dict[str, object],
    detected_after: Dict[str, object],
    actions: List[Dict[str, object]],
    checks_run: List[Dict[str, object]],
    remaining: int,
    exit_code: int,
    status: str,
) -> Dict[str, object]:
    return {
        'detected_before': detected_before,
        'detected_after': detected_after,
        'actions': actions,
        'checks_run': checks_run,
        'summary': {
            'remaining_opportunities': remaining,
            'exit_code': exit_code,
            'status': status,
        },
    }


def _options_payload(options: AutoOptimizationOptions) -> Dict[str, object]:
    return {
        'apply': options.apply,
        'checks': options.checks,
        'lint_checks': options.lint_checks,
        'optimize_markdown': options.optimize_markdown,
        'optimize_mermaid': options.optimize_mermaid,
        'run_workflow': options.run_workflow,
        'workflow_skip_likec4': options.workflow_skip_likec4,
        'compare_cache': options.compare_cache,
        'max_warnings': options.max_warnings,
        'max_workflow_seconds': options.max_workflow_seconds,
        'fallback_full_scope': options.fallback_full_scope,
        'fail_on_unfixed': options.fail_on_unfixed,
    }


def _write_report(root: Path, report_path: Path, payload: Dict[str, object]) -> Path:
    target = report_path if report_path.is_absolute() else root / report_path
    write_json_document(
        target,
        payload,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )
    return target

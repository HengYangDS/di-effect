"""Changed-scope test runtime helpers.

Responsibility: execute the changed-scope test workflow after CLI parsing has normalized user intent.
Usage: import from the changed-tests CLI shell and focused runtime tests.
Boundary: changed-scope runtime orchestration only; CLI parsing and target selection stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.repo.runtime.changed_scope.control_plane_env as control_plane_env_groups
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    require_frontloaded_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_explicit_governance_facts_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_changed_scope_guidance_for_tool,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    build_command_plane_changed_scope_source_states_from_args,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    changed_scope_explicit_diff_requested,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    normalized_changed_scope_bool_flag,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    normalized_changed_scope_text_arg,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    select_command_plane_changed_scope_source,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.tests.run_args import append_run_tests_args
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

from . import selection as changed_selection
from .common import prune_covered_paths

# ============================================================================
# Types and Constants
# ============================================================================

_RUN_TESTS_BASETEMP = str(Path('var') / 'tmp' / 'pytest')
_TEST_ENV_STRIP_NAMES = (
    *control_plane_env_groups.ALL_CONTROL_PLANE_TRANSPORT_ENV_NAMES,
    'DI_EFFECT_HOOKS',
)
_TEST_ENV_STRIP_PREFIXES = (
    'DI_EFFECT_PRE_COMMIT_',
    'DI_EFFECT_PRE_PUSH_',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_base(root: Path, base: Optional[str]) -> str:
    return resolve_diff_base(root, base, use_upstream=True)


def _fallback_paths(root: Path, fallback: str) -> List[Path]:
    if fallback == 'none':
        return []
    if fallback == 'tests':
        return [root / 'tests']
    return [root / 'tests' / 'unit']


def _requires_property_tests(paths: Sequence[Path]) -> bool:
    return any('property' in {part.lower() for part in path.parts} for path in paths)


def _build_test_env(*, root: Path, selected: Sequence[Path]) -> Dict[str, str]:
    env = apply_pythonpath(root=root)
    for key in list(env):
        if key in _TEST_ENV_STRIP_NAMES or key.startswith(_TEST_ENV_STRIP_PREFIXES):
            env.pop(key, None)
    if _requires_property_tests(selected):
        env['DI_EFFECT_PROPERTY_TESTS'] = '1'
    return env


def _changed_run_tests_overrides(args: RuntimeNamespace) -> Dict[str, object]:
    cov_fail_under = getattr(args, 'cov_fail_under', None)
    return {'no_cov_fail': bool(getattr(args, 'no_cov_fail', False) or cov_fail_under is None)}


def _split_passthrough_args(args: List[str]) -> Tuple[List[str], List[str]]:
    if '--' not in args:
        return args, []
    idx = args.index('--')
    return args[:idx], args[idx + 1 :]


def _validate_fallback(value: str) -> None:
    if value not in {'unit', 'tests', 'none'}:
        raise ValueError('fallback must be one of: unit, tests, none')


def _explicit_diff_scope_requested(args: RuntimeNamespace) -> bool:
    return changed_scope_explicit_diff_requested(
        base=getattr(args, 'base', None),
        head=getattr(args, 'head', 'HEAD'),
        default_head='HEAD',
    )


def _resolve_bound_changed_scope(root: Path) -> Optional[List[str]]:
    try:
        changed_scope = require_frontloaded_changed_scope_paths(root)
    except RuntimeError as exc:
        message = f'changed-scope control plane is invalid: {exc}'
        raise CLIError(
            message,
            exit_code=2,
        ) from exc
    return list(changed_scope) if changed_scope is not None else None


def _resolve_explicit_governance_manifest_scope(
    root: Path,
    manifest_path: str,
) -> List[str]:
    try:
        changed_scope = resolve_explicit_governance_facts_changed_scope_paths(
            root,
            manifest_path,
        )
    except RuntimeError as exc:
        raise CLIError(str(exc), exit_code=2) from exc
    return list(changed_scope)


def _frontloaded_scope_issue() -> str:
    guidance = resolve_command_plane_changed_scope_guidance_for_tool('test.changed')
    if guidance is None:
        return (
            'changed-tests execution requires explicit scope or front-loaded governance facts; '
            'use --governance-facts-manifest, --working-tree-scope, or --base/--head'
        )
    return guidance.render_missing_scope_message()


def _resolve_requested_scope_source(root: Path, args: RuntimeNamespace) -> str:
    governance_manifest_enabled = bool(
        normalized_changed_scope_text_arg(getattr(args, 'governance_facts_manifest', None))
    )
    working_tree_enabled = normalized_changed_scope_bool_flag(
        getattr(args, 'working_tree_scope', False)
    )
    diff_enabled = _explicit_diff_scope_requested(args)
    frontloaded_enabled = (
        control_plane_authority.governance_facts_authority_required()
        and not governance_manifest_enabled
        and not working_tree_enabled
        and not diff_enabled
    )
    if frontloaded_enabled:
        frontloaded_enabled = _resolve_bound_changed_scope(root) is not None
    try:
        source_states = build_command_plane_changed_scope_source_states_from_args(
            'test.changed',
            args,
            diff=diff_enabled,
            frontloaded_scope=frontloaded_enabled,
        )
        selected = select_command_plane_changed_scope_source(
            'test.changed',
            source_states=source_states,
            require_scope=False,
        )
    except ValueError as exc:
        raise CLIError(str(exc), exit_code=2) from exc
    if not selected:
        return 'unresolved'
    return selected


def _resolve_execution_scope(root: Path, args: RuntimeNamespace) -> Tuple[List[str], str, str]:
    governance_manifest_path = normalized_changed_scope_text_arg(
        getattr(args, 'governance_facts_manifest', None)
    )
    scope_source = _resolve_requested_scope_source(root, args)
    if scope_source == 'governance_facts_manifest':
        return (
            _resolve_explicit_governance_manifest_scope(root, governance_manifest_path),
            'GOVERNANCE_FACTS',
            'GOVERNANCE_FACTS',
        )
    if scope_source == 'working_tree_scope':
        return (
            list(
                resolve_changed_scope_paths(
                    root,
                    working_tree_scope=True,
                    include_untracked=True,
                )
            ),
            'WORKTREE',
            'WORKTREE',
        )
    if scope_source == 'frontloaded_scope':
        frontloaded_scope = _resolve_bound_changed_scope(root)
        if frontloaded_scope is None:
            raise CLIError(_frontloaded_scope_issue(), exit_code=2)
        return (frontloaded_scope, 'CONTROL_PLANE', 'CONTROL_PLANE')
    if scope_source == 'diff':
        base = _resolve_base(
            root, normalized_changed_scope_text_arg(getattr(args, 'base', None)) or None
        )
        head = normalized_changed_scope_text_arg(getattr(args, 'head', 'HEAD')) or 'HEAD'
        return (
            list(
                resolve_changed_scope_paths(
                    root,
                    base=base,
                    head=head,
                    merge_base=True,
                )
            ),
            base,
            head,
        )
    raise CLIError(_frontloaded_scope_issue(), exit_code=2)


def _run_changed_tests(args: RuntimeNamespace, remainder: List[str]) -> int:
    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='changed-tests.log',
        metadata={'tool': 'test.changed'},
    )

    files, base, head = _resolve_execution_scope(root, args)

    selected = prune_covered_paths(
        changed_selection._collect_tests(
            root,
            files,
            args.include_integration,
            args.include_e2e,
        )
    )

    pytest_args: List[str] = [str(path) for path in selected]
    if args.pytest_args:
        pytest_args.extend(args.pytest_args)
    pytest_args.extend(remainder)
    if not pytest_args:
        pytest_args.extend(str(path) for path in _fallback_paths(root, args.fallback))

    if not pytest_args and args.fallback == 'none' and not args.print_only:
        evidence.emit('No impacted tests selected; skipping test run.')
        finalize_evidence_run(
            evidence,
            'changed_tests',
            exit_code=0,
            extra={'base': base, 'head': head},
        )
        return 0

    if args.print_only:
        evidence.emit('Selected tests:')
        for path in pytest_args:
            evidence.emit(f'- {path}')
        finalize_evidence_run(
            evidence,
            'changed_tests',
            exit_code=0,
            extra={'base': base, 'head': head},
        )
        return 0

    run_args = build_required_command_plane_tool_command(
        'test.run',
        python_executable=sys.executable,
    )
    append_run_tests_args(
        run_args,
        args,
        overrides=_changed_run_tests_overrides(args),
        pytest_args=pytest_args,
    )
    run_args.extend(['--basetemp', _RUN_TESTS_BASETEMP])
    if evidence.evidence_dir:
        run_args.extend(['--evidence-dir', str(evidence.evidence_dir / 'tests')])

    exit_code = run_labeled_command(
        'Running changed tests',
        run_args,
        cwd=root,
        env=_build_test_env(root=root, selected=selected),
        emit=evidence.emit,
        execute=make_evidence_execute(evidence),
        emit_failure=False,
    )
    finalize_evidence_run(
        evidence,
        'changed_tests',
        exit_code=exit_code,
        extra={'base': base, 'head': head},
    )
    return exit_code

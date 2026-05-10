"""Module-dependency contract CLI.

Responsibility: validate same-assembly module imports against the tracked module dependency policy.
Usage: invoke via `di-effect repo check dependencies module-contracts`.
Boundary: scans governed Python modules and emits check reports only; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

import di_effect_tooling.repo.module.cache_inputs as module_dependency_cache_inputs
import di_effect_tooling.repo.module.dependency_policy as module_dependency_contracts
import di_effect_tooling.repo.policy.contracts.dependencies.modules as module_dependency_policy
import di_effect_tooling.repo.policy.scope.targets as policy_targets
from di_effect_tooling.cli.reporting.checks.lifecycle.changed_scope import changed_scope_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.runtime_support.parsing.changed_scope import ChangedScopeCliArgs
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = module_dependency_cache_inputs.CACHE_ENV
CACHE_PATH_ENV = module_dependency_cache_inputs.CACHE_PATH_ENV
CACHE_VERSION = module_dependency_cache_inputs.CACHE_VERSION
CHECK_TITLE = 'Module dependency contracts'
CHECK_HINT = (
    'update module_dependency_contracts.toml [module_scope] or move imports to an allowed scope'
)
CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.dependencies.module-contracts')
    + ' [--changed-only] [--base REF] [--head REF] [PATH ...]'
)
DEFAULT_CACHE_PATH = module_dependency_cache_inputs.DEFAULT_CACHE_PATH
_ENTRYPOINT_PATH = Path(__file__).resolve()

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_requested_paths(root: Path, args: ChangedScopeCliArgs) -> Optional[List[Path]]:
    if args.paths:
        return [Path(item) for item in args.paths]
    if not args.changed_only:
        return None
    changed_files = git_changed_files(root, args.base, args.head, include_untracked=False)
    if changed_files is None:
        emit_check_notice(
            CHECK_TITLE,
            notice='unable to resolve git changed files; falling back to full scan',
        )
        return None
    if policy_targets._requires_full_module_dependency_contracts_scan(changed_files):
        return None
    return [
        Path(item)
        for item in policy_targets.collect_module_dependency_contract_targets(
            root,
            changed_files,
        )
    ]


def _run(args: ChangedScopeCliArgs) -> int:
    root = repo_root()
    if args.paths and args.changed_only:
        emit_check_error(
            CHECK_TITLE,
            reason='--changed-only cannot be combined with explicit paths',
        )
        return 2
    requested_paths = _resolve_requested_paths(root, args)
    if args.changed_only and requested_paths == []:
        emit_check_skip(CHECK_TITLE, reason='no changed governed files')
        return 0
    policy_state = module_dependency_contracts.load_module_dependency_contracts(root)
    allowed_target_ids_by_scope_id = {
        scope_id: set(target_ids)
        for scope_id, target_ids in policy_state.allowed_target_ids_by_scope_id.items()
    }
    governed_files = module_dependency_policy.iter_governed_python_files(
        root,
        requested_paths or None,
        scope_rows=policy_state.scope_rows,
    )
    cache_key = module_dependency_policy.cache_key(governed_files)
    return run_fingerprint_issue_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=cache_key,
        fingerprint_provider=lambda: module_dependency_policy.compute_fingerprint(
            root,
            governed_files,
            input_paths=module_dependency_cache_inputs.MODULE_DEPENDENCY_CONTRACTS_CACHE_INPUT_PATHS,
            script_path=_ENTRYPOINT_PATH,
        ),
        collect_issues=lambda: module_dependency_policy.collect_module_scope_violations_for_files(
            root,
            governed_files,
            scope_rows=policy_state.scope_rows,
            allowed_target_ids_by_scope_id=allowed_target_ids_by_scope_id,
        ),
        hint=CHECK_HINT,
        emit_skip=emit_check_skip,
    )


# ============================================================================
# Module State
# ============================================================================

main = changed_scope_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description='Validate same-assembly module imports against module dependency contracts.',
    run_check=_run,
    missing_value_message='Missing value for option: {option}',
    unsupported_option_message='Unsupported argument: {option}',
)

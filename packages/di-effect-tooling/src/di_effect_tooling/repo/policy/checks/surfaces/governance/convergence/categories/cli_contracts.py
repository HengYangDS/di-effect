"""CLI-contract convergence-shape category detection.

Responsibility: detect copied Typer option declarations that should use canonical CLI contracts.
Usage: import `cli_contract_copy_category_records(...)` from the shape classifier.
Boundary: AST predicates for CLI-contract copy categories only; reporting stays in shape modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Optional
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_CACHE_CLI_OPTION_OWNER_SUFFIX = '/cli/runtime_support/cache.py'
_CACHE_CLI_OPTION_FLAGS = frozenset(('--cache-path', '--cache/--no-cache'))
_EVIDENCE_CLI_OPTION_OWNER_SUFFIX = '/evidence/location.py'
_EVIDENCE_CLI_OPTION_FLAGS = frozenset(('--evidence-dir', '--evidence-tag'))
_ENV_FILE_CLI_CONTRACT_OWNER_SUFFIX = '/cli/runtime_support/contracts/env_file.py'
_ENV_FILE_CLI_OPTION_FLAGS = frozenset(('--env-file', '--no-env-file'))
_COMMAND_SURFACE_CLI_CONTRACT_OWNER_SUFFIX = '/cli/runtime_support/contracts/surface.py'
_COMMAND_SURFACE_OPTION_FLAGS = frozenset(
    (
        '--check',
        '--dry-run',
        '--json',
        '--json-lines',
        '--quiet',
        '--quiet/--verbose',
        '--strict',
    )
)
_TASK_LIFECYCLE_CLI_CONTRACT_OWNER_SUFFIX = '/cli/runtime_support/contracts/task_lifecycle.py'
_TASK_LIFECYCLE_CLI_SCAN_ROOTS = (
    '/cli/runtime_support/',
    '/repo/task_branch/',
    '/repo/task_closeout/',
    '/repo/task_worktree/',
    '/repo/task_execution/',
    '/repo/workspace/',
)
_TASK_LIFECYCLE_OPTION_FLAGS = frozenset(
    (
        '--archive-root',
        '--base-ref',
        '--expected-primary-branch',
        '--path',
    )
)
_TASK_LIFECYCLE_ARGUMENT_HELPS = frozenset(
    (
        'Task branch suffix or full task/* branch name.',
        'One or more task branch suffixes or full task/* branch names.',
    )
)
_TEMPORAL_RUNTIME_CLI_CONTRACT_OWNER_SUFFIX = '/repo/temporal_runtime/contract.py'
_TEMPORAL_RUNTIME_CLI_ROOT = '/repo/temporal_runtime/'
_TEMPORAL_RUNTIME_OPTION_FLAGS = frozenset(
    (
        '--events-path',
        '--report-path',
        '--temporal-jobs',
    )
)
_CHANGED_SCOPE_CLI_CONTRACT_OWNER_SUFFIX = '/cli/runtime_support/contracts/changed_scope.py'
_CHANGED_SCOPE_CLI_SCAN_ROOTS = (
    '/docs/checks/',
    '/lint/cli/',
    '/repo/changed_scope/cli/',
    '/repo/package/metadata/consistency/',
    '/repo/policy/checks/cli/',
)
_CHANGED_SCOPE_OPTION_FLAGS = frozenset(
    (
        '--changed-only',
        '--changed-only/--all',
        '--changed-only/--full-scope',
        '--base',
        '--head',
    )
)

# ============================================================================
# Public API
# ============================================================================


def cli_contract_copy_category_records(rel: str, tree: ast.AST) -> Tuple[Tuple[str, bool], ...]:
    """Return CLI-contract convergence category records for one parsed module."""
    return (
        ('cache_cli_option_copies', _has_cache_cli_option_copy(rel, tree)),
        ('evidence_cli_option_copies', _has_evidence_cli_option_copy(rel, tree)),
        ('env_file_cli_contract_copies', _has_env_file_cli_contract_copy(rel, tree)),
        (
            'command_surface_cli_contract_copies',
            _has_command_surface_cli_contract_copy(rel, tree),
        ),
        ('task_lifecycle_cli_contract_copies', _has_task_lifecycle_cli_contract_copy(rel, tree)),
        (
            'temporal_runtime_cli_contract_copies',
            _has_temporal_runtime_cli_contract_copy(rel, tree),
        ),
        ('changed_scope_cli_contract_copies', _has_changed_scope_cli_contract_copy(rel, tree)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _has_cache_cli_option_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_CACHE_CLI_OPTION_OWNER_SUFFIX):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_typer_option_call(node):
            continue
        if any(_string_constant(arg) in _CACHE_CLI_OPTION_FLAGS for arg in node.args):
            return True
    return False


def _has_evidence_cli_option_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_EVIDENCE_CLI_OPTION_OWNER_SUFFIX):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_typer_option_call(node):
            continue
        if any(_string_constant(arg) in _EVIDENCE_CLI_OPTION_FLAGS for arg in node.args):
            return True
    return False


def _has_env_file_cli_contract_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_ENV_FILE_CLI_CONTRACT_OWNER_SUFFIX):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_typer_option_call(node):
            continue
        if any(_string_constant(arg) in _ENV_FILE_CLI_OPTION_FLAGS for arg in node.args):
            return True
    return False


def _has_command_surface_cli_contract_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_COMMAND_SURFACE_CLI_CONTRACT_OWNER_SUFFIX):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_typer_option_call(node):
            continue
        if any(_string_constant(arg) in _COMMAND_SURFACE_OPTION_FLAGS for arg in node.args):
            return True
    return False


def _has_task_lifecycle_cli_contract_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_TASK_LIFECYCLE_CLI_CONTRACT_OWNER_SUFFIX):
        return False
    if not any(root in rel for root in _TASK_LIFECYCLE_CLI_SCAN_ROOTS):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _is_typer_option_call(node) and any(
            _string_constant(arg) in _TASK_LIFECYCLE_OPTION_FLAGS for arg in node.args
        ):
            return True
        if (
            _is_typer_argument_call(node)
            and _keyword_string(node, 'help') in _TASK_LIFECYCLE_ARGUMENT_HELPS
        ):
            return True
    return False


def _has_temporal_runtime_cli_contract_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_TEMPORAL_RUNTIME_CLI_CONTRACT_OWNER_SUFFIX):
        return False
    if _TEMPORAL_RUNTIME_CLI_ROOT not in rel:
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_typer_option_call(node):
            continue
        if any(_string_constant(arg) in _TEMPORAL_RUNTIME_OPTION_FLAGS for arg in node.args):
            return True
    return False


def _has_changed_scope_cli_contract_copy(rel: str, tree: ast.AST) -> bool:
    if rel.endswith(_CHANGED_SCOPE_CLI_CONTRACT_OWNER_SUFFIX):
        return False
    if not any(root in rel for root in _CHANGED_SCOPE_CLI_SCAN_ROOTS):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_typer_option_call(node):
            continue
        if any(_string_constant(arg) in _CHANGED_SCOPE_OPTION_FLAGS for arg in node.args):
            return True
    return False


def _is_typer_option_call(node: ast.Call) -> bool:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr == 'Option'
    return isinstance(func, ast.Name) and func.id == 'Option'


def _is_typer_argument_call(node: ast.Call) -> bool:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr == 'Argument'
    return isinstance(func, ast.Name) and func.id == 'Argument'


def _keyword_string(node: ast.Call, name: str) -> Optional[str]:
    for keyword in node.keywords:
        if keyword.arg == name:
            return _string_constant(keyword.value)
    return None


def _string_constant(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None

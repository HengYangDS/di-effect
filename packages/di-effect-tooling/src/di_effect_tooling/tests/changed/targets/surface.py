"""Changed-scope executable surface target helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.layout.githooks import githook_surface_tags
from di_effect_tooling.repo.layout.workspace import TESTS_DIRNAME
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)
from di_effect_tooling.tests.changed.common import unique_existing_paths

# ============================================================================
# Types and Constants
# ============================================================================

_GITHOOK_CORE_REPO_TESTS = (
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'test_githooks_real_files.py',
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'test_githook_surface_language.py',
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'test_githook_governance_closure.py',
)
_GITHOOK_ENTRYPOINT_TESTS = (
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'test_githook_entrypoint_surfaces.py',
)
_EXECUTABLE_SURFACE_ALIAS_SHELL_TESTS = (
    Path('tests')
    / 'unit'
    / 'di_effect_tooling'
    / 'repo'
    / 'test_executable_surface_alias_shells.py',
)
_CLI_FRAMEWORK_POLICY_PATH = Path('.config') / 'tooling' / 'repo' / 'cli_framework.toml'
_CLI_FRAMEWORK_POLICY_TESTS = (
    Path('tests') / 'unit' / 'di_effect_tooling' / 'repo' / 'test_cli_framework_policy.py',
    Path('tests')
    / 'unit'
    / 'di_effect_tooling'
    / 'repo'
    / 'policy'
    / 'checks'
    / 'cli'
    / 'interface'
    / 'test_framework.py',
)
_COMMAND_PLANE_REGISTRY_CONTRACT_TESTS = (
    Path('tests')
    / 'unit'
    / 'di_effect_tooling'
    / 'repo'
    / 'runtime'
    / 'test_command_plane_registry_catalog.py',
    Path('tests')
    / 'unit'
    / 'di_effect_tooling'
    / 'repo'
    / 'runtime'
    / 'test_command_plane_cyclopts_pilots.py',
)
_GITHOOK_TESTS_BY_SURFACE_TAG: dict[str, tuple[Path, ...]] = {
    'tracked_surface': _GITHOOK_CORE_REPO_TESTS,
    'direct_entrypoint': _GITHOOK_ENTRYPOINT_TESTS,
    'runtime_entrypoint': _GITHOOK_ENTRYPOINT_TESTS,
    'branch_cleanup': _GITHOOK_CORE_REPO_TESTS,
    'changed_scope': _GITHOOK_CORE_REPO_TESTS,
    'commit_msg': _GITHOOK_CORE_REPO_TESTS,
    'hook_coordination': _GITHOOK_CORE_REPO_TESTS,
    'hook_shared': _GITHOOK_CORE_REPO_TESTS,
    'hook_steps': _GITHOOK_CORE_REPO_TESTS,
    'primary_worktree': _GITHOOK_CORE_REPO_TESTS,
    'post_checkout': _GITHOOK_CORE_REPO_TESTS,
    'pre_commit': _GITHOOK_CORE_REPO_TESTS,
    'pre_push': _GITHOOK_CORE_REPO_TESTS,
    'prepare_commit_msg': _GITHOOK_CORE_REPO_TESTS,
    'repo_env': _GITHOOK_CORE_REPO_TESTS,
    'repo_docker': _GITHOOK_CORE_REPO_TESTS,
    'repo_governance': _GITHOOK_CORE_REPO_TESTS,
    'repo_loading': _GITHOOK_CORE_REPO_TESTS,
    'repo_policy': _GITHOOK_CORE_REPO_TESTS,
    'repo_runtime': _GITHOOK_CORE_REPO_TESTS,
}

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_test_path_targets(root: Path, path: str) -> list[Path]:
    if not path.startswith(f'{TESTS_DIRNAME}/'):
        return []
    candidate = root / Path(path)
    if not candidate.exists():
        return []
    if candidate.is_dir():
        return [candidate]
    if candidate.suffix != '.py':
        return []
    if candidate.name.startswith('test_'):
        return [candidate]
    return [candidate.parent]


def _collect_hook_tests(root: Path, path: str) -> list[Path]:
    selected: list[Path] = []
    for tag in githook_surface_tags(path):
        selected.extend(root / relative for relative in _GITHOOK_TESTS_BY_SURFACE_TAG.get(tag, ()))
    return unique_existing_paths(selected)


def _has_main_guard(text: str, *, filename: str) -> bool:
    try:
        tree = ast.parse(text, filename=filename)
    except SyntaxError:
        return False
    for node in tree.body:
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if not isinstance(test, ast.Compare):
            continue
        if not isinstance(test.left, ast.Name) or test.left.id != '__name__':
            continue
        if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
            continue
        if len(test.comparators) != 1:
            continue
        comparator = test.comparators[0]
        if isinstance(comparator, ast.Constant) and comparator.value == '__main__':
            return True
    return False


def _collect_executable_surface_tests(root: Path, path: str) -> list[Path]:
    candidate = root / Path(path)
    if not candidate.exists() or candidate.is_dir():
        return []
    if candidate.suffix not in ('', '.py'):
        return []
    text = read_text(candidate, encoding='utf-8')
    if not _has_main_guard(text, filename=path):
        return []
    return unique_existing_paths(
        root / relative for relative in _EXECUTABLE_SURFACE_ALIAS_SHELL_TESTS
    )


def _collect_command_plane_contract_tests(root: Path, path: str) -> list[Path]:
    normalized = Path(path)
    selected: list[Path] = []
    if normalized == _CLI_FRAMEWORK_POLICY_PATH:
        selected.extend(root / relative for relative in _CLI_FRAMEWORK_POLICY_TESTS)
        selected.extend(root / relative for relative in _COMMAND_PLANE_REGISTRY_CONTRACT_TESTS)
    if _is_command_plane_registry_payload(normalized):
        selected.extend(root / relative for relative in _COMMAND_PLANE_REGISTRY_CONTRACT_TESTS)
    return unique_existing_paths(selected)


def _is_command_plane_registry_payload(path: Path) -> bool:
    if path == CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH:
        return True
    return (
        path.suffix == '.json'
        and len(path.parts) > len(CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.parts)
        and path.parts[: len(CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.parts)]
        == CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.parts
    )

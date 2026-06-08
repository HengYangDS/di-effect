"""CLI config wiring inspection helpers.

Responsibility: audit repository CLI command sources for governed config-option wiring.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository inspection and cache state only; no CLI bootstrap or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import os
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import append_path_content_tokens
from di_effect_core.runtime.fingerprints.filesystem_paths import fingerprint_path_label
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.metadata.inventory.discovery import iter_cli_command_sources
from di_effect_tooling.repo.module.import_surface import resolve_module_file

from ._config.policy import CLI_CONFIG_CACHE_ENABLE_ENV
from ._config.policy import CLI_CONFIG_CACHE_PATH_ENV
from ._config.policy import CLI_CONFIG_CACHE_VERSION
from ._config.policy import CLI_CONFIG_CYCLOPTS_REQUIRED_TOKENS
from ._config.policy import CLI_CONFIG_DEFAULT_CACHE_PATH
from ._config.policy import CLI_CONFIG_DOC_PATH
from ._config.policy import CLI_CONFIG_ENTRYPOINT_TOKENS
from ._config.policy import CLI_CONFIG_POLICY_DEFAULT_PATH
from ._config.policy import CLI_CONFIG_POLICY_ENV
from ._config.policy import CLI_CONFIG_REQUIRED_TOKENS
from ._config.policy import CLI_CONFIG_SCRIPT_PATH_GUIDANCE

if TYPE_CHECKING:
    from collections.abc import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'CLI config wiring'
CHECK_HINT = (
    'wire CONFIG_OPTION, CONFIG_SECTION_OPTION, LOG_JSON_OPTION, '
    f'and {CLI_CONFIG_SCRIPT_PATH_GUIDANCE!s}'
)
CACHE_ENV = str(CLI_CONFIG_CACHE_ENABLE_ENV)
CACHE_PATH_ENV = str(CLI_CONFIG_CACHE_PATH_ENV)
CACHE_VERSION = CLI_CONFIG_CACHE_VERSION
CACHE_KEY = 'cli_config'
DEFAULT_CACHE_PATH = Path(str(CLI_CONFIG_DEFAULT_CACHE_PATH))
_DOC_PATH = str(CLI_CONFIG_DOC_PATH)
_ENTRYPOINT_TOKENS = tuple(
    str(token) for token in cast('Sequence[object]', CLI_CONFIG_ENTRYPOINT_TOKENS)
)
_REQUIRED_TOKENS = tuple(
    str(token) for token in cast('Sequence[object]', CLI_CONFIG_REQUIRED_TOKENS)
)
_CYCLOPTS_REQUIRED_TOKENS = tuple(
    str(token) for token in cast('Sequence[object]', CLI_CONFIG_CYCLOPTS_REQUIRED_TOKENS)
)
_WRAPPER_BOOTSTRAP_TOKEN = 'bootstrap_entrypoint('  # noqa: S105

# ============================================================================
# Public API
# ============================================================================


def missing_cli_config_tokens(text: str) -> list[str]:
    """Return governed CLI config tokens missing from one script body."""
    if 'build_prepared_command_entrypoint' in text:
        if _has_missing_explicit_runner(text, call_name='build_prepared_command_entrypoint'):
            return ['explicit runner= or runner_attr= for build_prepared_command_entrypoint']
        return []
    if 'build_check_command' in text:
        if _has_missing_explicit_runner(text, call_name='build_check_command'):
            return ['explicit runner= or runner_attr= for build_check_command']
        return []
    if 'prepare_cyclopts_callback_args' in text:
        return [token for token in _CYCLOPTS_REQUIRED_TOKENS if token not in text]
    missing = [token for token in _REQUIRED_TOKENS if token not in text]
    if not any(token in text for token in _ENTRYPOINT_TOKENS):
        missing.append('one of: {}'.format(', '.join(_ENTRYPOINT_TOKENS)))
    if 'run_local_prepared_command' in text and _has_missing_explicit_runner(
        text,
        call_name='run_local_prepared_command',
    ):
        missing.append('explicit runner= for run_local_prepared_command')
    if 'run_prepared_command' in text and _has_missing_explicit_runner(
        text,
        call_name='run_prepared_command',
    ):
        missing.append('explicit runner= or runner_attr= for run_prepared_command')
    return missing


def collect_cli_config_failures(root: Path) -> list[str]:
    """Collect CLI config wiring failures for one repository root."""
    failures: list[str] = []
    doc_path = root / Path(_DOC_PATH)
    if not doc_path.exists():
        failures.append(f'Missing CLI config doc: {Path(_DOC_PATH).as_posix()}')
    for path in iter_cli_command_sources(root):
        try:
            text = _read_effective_cli_contract_text(root, path)
        except OSError:
            continue
        if not _is_governed_cli_config_candidate(text):
            continue
        missing = missing_cli_config_tokens(text)
        if missing:
            rel = path.relative_to(root).as_posix()
            failures.append('{} missing: {}'.format(rel, ', '.join(missing)))
    return failures


def compute_cli_config_fingerprint(root: Path) -> str | None:
    """Compute a cache fingerprint for CLI config inspection inputs."""
    return _compute_fingerprint(root)


# ============================================================================
# Private Helpers
# ============================================================================


def _compute_fingerprint(root: Path) -> str | None:
    tokens = [f'version:{CACHE_VERSION}']
    if not append_path_content_tokens(tokens, [Path(__file__).resolve()], root=root):
        return None
    policy_path = _effective_policy_path(root)
    if policy_path.exists() and not append_path_content_tokens(
        tokens,
        [policy_path.resolve()],
        root=root,
    ):
        return None
    if not policy_path.exists():
        tokens.append(f'policy-missing:{fingerprint_path_label(policy_path, root=root)}')
    doc_path = root / Path(_DOC_PATH)
    if doc_path.exists() and not append_path_content_tokens(
        tokens,
        [doc_path.resolve()],
        root=root,
    ):
        return None
    sources = list(_collect_fingerprint_sources(root))
    if sources and not append_path_content_tokens(tokens, sorted(sources), root=root):
        return None
    if not sources:
        tokens.append('sources:none')
    return fingerprint_tokens(tokens)


def _effective_policy_path(root: Path) -> Path:
    raw_path = str(os.environ.get(CLI_CONFIG_POLICY_ENV) or CLI_CONFIG_POLICY_DEFAULT_PATH)
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return root / path


def _collect_fingerprint_sources(root: Path) -> tuple[Path, ...]:
    sources = set()
    for path in iter_cli_command_sources(root):
        resolved = path.resolve()
        sources.add(resolved)
        sources.add(_resolve_effective_cli_contract_path(root, path).resolve())
    return tuple(sorted(sources))


def _read_effective_cli_contract_text(root: Path, path: Path) -> str:
    target = _resolve_effective_cli_contract_path(root, path)
    return read_text(target, encoding='utf-8')


def _is_governed_cli_config_candidate(text: str) -> bool:
    if any(token in text for token in _REQUIRED_TOKENS):
        return True
    if any(token in text for token in _ENTRYPOINT_TOKENS):
        return True
    return 'Typer(' in text or '@app.command' in text or 'run_app(app)' in text


def _resolve_effective_cli_contract_path(
    root: Path,
    path: Path,
    visited: set[Path] | None = None,
) -> Path:
    resolved = path.resolve()
    seen = visited or set()
    if resolved in seen:
        return resolved
    seen.add(resolved)
    try:
        text = read_text(resolved, encoding='utf-8')
    except OSError:
        return resolved
    delegate = None
    if _WRAPPER_BOOTSTRAP_TOKEN in text:
        delegate = _resolve_wrapper_delegate_file(root, text)
    if delegate is None:
        delegate = _resolve_run_app_builder_delegate_file(root, text)
    if delegate is None:
        return resolved
    return _resolve_effective_cli_contract_path(root, delegate, visited=seen)


def _resolve_wrapper_delegate_file(root: Path, text: str) -> Path | None:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    delegated_app_names = _wrapper_run_app_delegate_names(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        for alias in node.names:
            local_name = str(alias.asname or alias.name or '').strip()
            if alias.name == 'main':
                candidate = _resolve_repo_module_file(root, node.module)
                if candidate is not None:
                    return candidate
                continue
            if alias.name != 'app' or local_name not in delegated_app_names:
                continue
            candidate = _resolve_repo_module_file(root, node.module)
            if candidate is not None:
                return candidate
    return None


def _wrapper_run_app_delegate_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        if node.func.id != 'run_app' or not node.args:
            continue
        argument = node.args[0]
        if isinstance(argument, ast.Name) and argument.id:
            names.add(argument.id)
    return names


def _resolve_run_app_builder_delegate_file(root: Path, text: str) -> Path | None:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    builder_names = _run_app_builder_call_names(tree)
    builder_names.update(_assigned_builder_call_names(tree, _wrapper_run_app_delegate_names(tree)))
    if not builder_names:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        for alias in node.names:
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name not in builder_names:
                continue
            candidate = _resolve_repo_module_file(root, node.module)
            if candidate is not None:
                return candidate
    return None


def _run_app_builder_call_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        if node.func.id != 'run_app' or not node.args:
            continue
        argument = node.args[0]
        if not isinstance(argument, ast.Call) or not isinstance(argument.func, ast.Name):
            continue
        names.add(argument.func.id)
    return names


def _assigned_builder_call_names(tree: ast.AST, app_names: set[str]) -> set[str]:
    names: set[str] = set()
    if not app_names:
        return names
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(
            isinstance(target, ast.Name) and target.id in app_names for target in node.targets
        ):
            continue
        value = node.value
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
            names.add(value.func.id)
    return names


def _resolve_repo_module_file(root: Path, module: str) -> Path | None:
    candidate = resolve_module_file(root, module)
    if candidate is not None:
        return candidate
    rel_path = Path(*module.split('.'))
    module_file = (root / rel_path).with_suffix('.py')
    if module_file.is_file():
        return module_file
    package_init = root / rel_path / '__init__.py'
    if package_init.is_file():
        return package_init
    return None


def _has_missing_explicit_runner(text: str, *, call_name: str) -> bool:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return True
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        if node.func.id != call_name:
            continue
        if any(
            getattr(keyword, 'arg', None) in {'runner', 'runner_attr'} for keyword in node.keywords
        ):
            continue
        return True
    return False

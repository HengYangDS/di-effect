"""Policy workflow helpers for gate step orchestration.

Responsibility: Provide reusable step construction/filtering and env shaping.
Usage: Reuse in policy-like runners to avoid duplicating gate orchestration helpers.
Boundary: Pure step metadata logic without direct process execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_FAST_STEP_ENV_OVERRIDES',
    'build_step',
    'resolve_step_env',
    'should_run_step',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_FAST_STEP_ENV_OVERRIDES: Dict[str, Dict[str, str]] = {
    'Check CLI smoke': {
        'DI_EFFECT_CLI_SMOKE_VERSION': '0',
        'DI_EFFECT_CLI_SMOKE_CACHE': '1',
        'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
    },
    'Check CLI config wiring': {
        'DI_EFFECT_CLI_CONFIG_CACHE': '1',
        'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
    },
    'Check CLI framework': {
        'DI_EFFECT_CLI_FRAMEWORK_CACHE': '1',
    },
    'Check CLI completions': {
        'DI_EFFECT_CLI_COMPLETIONS_CACHE': '1',
        'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
    },
    'Check compat imports': {
        'DI_EFFECT_COMPAT_IMPORTS_CACHE': '1',
    },
    'Check CLI inventory': {
        'DI_EFFECT_CLI_INVENTORY_CACHE': '1',
        'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
        'DI_EFFECT_CLI_DOCSTRING_CACHE': '1',
        'DI_EFFECT_CLI_INVENTORY_SKIP_FORMAT_IF_UNCHANGED': '1',
    },
    'Check CLI plugins': {
        'DI_EFFECT_CLI_PLUGINS_CACHE': '1',
    },
    'Check markdown lint': {
        'DI_EFFECT_MARKDOWN_LINT_CACHE': '1',
    },
    'Check markdown format': {
        'DI_EFFECT_MARKDOWN_FORMAT_CACHE': '1',
    },
    'Check doc registry sync': {
        'DI_EFFECT_DOC_REGISTRY_SYNC_CACHE': '1',
    },
    'Check markdown format (mdformat)': {
        'DI_EFFECT_MDFORMAT_CACHE': '1',
    },
    'Check markdown line breaks': {
        'DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE': '1',
    },
    'Check markdown structure': {
        'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE': '1',
    },
    'Check module dependency contracts': {
        'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE': '1',
    },
    'Check import boundary contracts': {
        'DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_CACHE': '1',
    },
    'Check OpenSpec artifact path contract': {
        'DI_EFFECT_OPENSPEC_ARTIFACT_PATHS_CACHE': '1',
    },
    'Check module layout': {
        'DI_EFFECT_MODULE_LAYOUT_CACHE': '0',
    },
    'Check BOM markers and line endings': {
        'DI_EFFECT_BOM_CACHE': '1',
    },
    'Check docstring coverage': {
        'DI_EFFECT_DOCSTR_COVERAGE_CACHE': '1',
    },
    'Check governance mapping': {
        'DI_EFFECT_GOVERNANCE_MAPPING_CACHE': '1',
    },
    'Check non-canonical artifact paths': {
        'DI_EFFECT_ARTIFACT_PATHS_CACHE': '1',
    },
    'Check plugin manifest schema': {
        'DI_EFFECT_PLUGIN_MANIFEST_CACHE': '1',
    },
    'Check package import contracts': {
        'DI_EFFECT_PACKAGE_IMPORT_CONTRACTS_CACHE': '1',
    },
    'Check pydoclint': {
        'DI_EFFECT_PYDOCLINT_CACHE': '1',
    },
    'Check mypy': {
        'DI_EFFECT_MYPY_CACHE': '1',
    },
}

# ============================================================================
# Public API
# ============================================================================


def build_step(
    *,
    label: str,
    command: Sequence[str],
    requires: Optional[Sequence[str]] = None,
    modes: Optional[Sequence[str]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Build a normalized policy-step mapping.

    Args:
        label (str): Human-readable step label.
        command (Sequence[str]): Step command argv.
        requires (Optional[Sequence[str]]): Change-flag requirements.
        modes (Optional[Sequence[str]]): Allowed policy modes.
        env (Optional[Mapping[str, str]]): Per-step environment overrides.

    Returns:
        Dict[str, object]: Step mapping with normalized list fields.
    """
    step: Dict[str, object] = {
        'label': label,
        'command': list(command),
        'requires': list(requires or ()),
        'modes': list(modes or ()),
    }
    if env:
        step['env'] = dict(env)
    return step


def should_run_step(
    step: Mapping[str, object],
    *,
    changed_only: bool,
    flags: Mapping[str, bool],
    changed_files: Optional[Sequence[str]],
    policy_mode: str,
) -> bool:
    """Return whether a policy step should run.

    Args:
        step (Mapping[str, object]): Step mapping.
        changed_only (bool): Whether changed-only mode is enabled.
        flags (Mapping[str, bool]): Change flags lookup.
        changed_files (Optional[Sequence[str]]): Changed file list, or ``None``.
        policy_mode (str): Active policy mode.

    Returns:
        bool: ``True`` when the step should execute.
    """
    if bool(step.get('disabled')):
        return False
    raw_modes = step.get('modes') or ()
    modes = [str(item) for item in raw_modes] if isinstance(raw_modes, (list, tuple, set)) else ()
    if modes and policy_mode not in modes:
        return False
    if not changed_only or changed_files is None:
        return True
    raw_requires = step.get('requires') or ()
    requires = (
        [str(item) for item in raw_requires] if isinstance(raw_requires, (list, tuple, set)) else ()
    )
    if not requires:
        return True
    return any(bool(flags.get(requirement, False)) for requirement in requires)


def resolve_step_env(
    *,
    label: str,
    env: Mapping[str, str],
    policy_mode: str,
    fast_modes: Set[str],
    fast_env_overrides: Optional[Mapping[str, Mapping[str, str]]] = None,
    clear_pythonpath_labels: Optional[Set[str]] = None,
    step_env_overrides: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Resolve per-step environment overrides.

    Args:
        label (str): Step label.
        env (Mapping[str, str]): Base environment.
        policy_mode (str): Active policy mode.
        fast_modes (Set[str]): Modes that enable cache-oriented overrides.
        fast_env_overrides (Optional[Mapping[str, Mapping[str, str]]]): Per-label env defaults.
        clear_pythonpath_labels (Optional[Set[str]]): Labels that clear ``PYTHONPATH``.
        step_env_overrides (Optional[Mapping[str, str]]): Explicit per-step env overrides.

    Returns:
        Dict[str, str]: Effective step environment.
    """
    step_env = dict(env)
    if clear_pythonpath_labels and label in clear_pythonpath_labels:
        step_env.pop('PYTHONPATH', None)
    if policy_mode in fast_modes:
        override_map = fast_env_overrides or DEFAULT_FAST_STEP_ENV_OVERRIDES
        updates = override_map.get(label)
        if updates:
            for key, value in updates.items():
                step_env.setdefault(key, value)
    if step_env_overrides:
        for key, value in step_env_overrides.items():
            step_env[str(key)] = str(value)
    return step_env

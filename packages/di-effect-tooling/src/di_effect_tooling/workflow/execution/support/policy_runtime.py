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
        'DI_EFFECT_MODULE_LAYOUT_CACHE': '1',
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
    step_id: Optional[str] = None,
    requires: Optional[Sequence[str]] = None,
    modes: Optional[Sequence[str]] = None,
    env: Optional[Mapping[str, str]] = None,
    skip_when_no_changed_files: bool = False,
) -> Dict[str, object]:
    """Build a normalized policy-step mapping."""
    if command is None:
        raise ValueError(f'policy step command is not resolved: {label}')
    step: Dict[str, object] = {
        'label': label,
        'command': list(command),
        'requires': list(requires or ()),
        'modes': list(modes or ()),
    }
    if step_id:
        step['step_id'] = str(step_id)
    if env:
        step['env'] = dict(env)
    if skip_when_no_changed_files:
        step['skip_when_no_changed_files'] = True
    return step


def should_run_step(
    step: Mapping[str, object],
    *,
    changed_only: bool,
    flags: Mapping[str, bool],
    changed_files: Optional[Sequence[str]],
    policy_mode: str,
) -> bool:
    """Return whether a policy step should run."""
    if bool(step.get('disabled')):
        return False
    raw_modes = step.get('modes') or ()
    modes = [str(item) for item in raw_modes] if isinstance(raw_modes, (list, tuple, set)) else ()
    if modes and policy_mode not in modes:
        return False
    if not changed_only or changed_files is None:
        return True
    if not changed_files and bool(step.get('skip_when_no_changed_files')):
        return False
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
    fast_env_updates: Optional[Mapping[str, str]] = None,
    clear_pythonpath_labels: Optional[Set[str]] = None,
    clear_pythonpath: bool = False,
    step_env_overrides: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Resolve per-step environment overrides."""
    step_env = dict(env)
    if clear_pythonpath or (clear_pythonpath_labels and label in clear_pythonpath_labels):
        step_env.pop('PYTHONPATH', None)
    if policy_mode in fast_modes:
        if fast_env_updates is not None:
            updates = fast_env_updates
        else:
            override_map = fast_env_overrides or DEFAULT_FAST_STEP_ENV_OVERRIDES
            updates = override_map.get(label)
        if updates:
            for key, value in updates.items():
                step_env.setdefault(str(key), str(value))
    if step_env_overrides:
        for key, value in step_env_overrides.items():
            step_env[str(key)] = str(value)
    return step_env

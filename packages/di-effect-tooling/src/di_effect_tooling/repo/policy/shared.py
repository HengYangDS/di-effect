"""Common policy runtime adapters."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.policy.constants import CLEAR_PYTHONPATH_LABELS
from di_effect_tooling.repo.policy.constants import FAST_POLICY_MODES
from di_effect_tooling.repo.policy.constants import FAST_STEP_ENV_OVERRIDES
from di_effect_tooling.workflow.policy_runtime import build_step as build_policy_step
from di_effect_tooling.workflow.policy_runtime import resolve_step_env
from di_effect_tooling.workflow.policy_runtime import should_run_step as should_run_policy_step

# ============================================================================
# Helpers
# ============================================================================

POLICY_GROUP_ORDER: Tuple[str, ...] = (
    'bootstrap',
    'dependencies',
    'mcp_runtime',
    'cli_surface',
    'repo_structure',
    'spec_workflow',
    'work_tracking',
    'docs',
    'python_quality',
    'security',
    'governance',
    'reporting',
    'misc',
)

_GROUP_LABELS = {
    'bootstrap': 'Bootstrap/Sync',
    'dependencies': 'Dependency & Metadata',
    'mcp_runtime': 'MCP Runtime',
    'cli_surface': 'CLI Surface',
    'repo_structure': 'Repo Structure',
    'spec_workflow': 'Spec Workflow',
    'work_tracking': 'Work Tracking',
    'docs': 'Docs & Markdown',
    'python_quality': 'Python Quality',
    'security': 'Security & Resources',
    'governance': 'Governance',
    'reporting': 'Reports & Audits',
    'misc': 'Misc',
}

_GROUP_INDEX = {name: idx for idx, name in enumerate(POLICY_GROUP_ORDER)}


def _make_step(
    label: str,
    command: List[str],
    requires: Optional[List[str]] = None,
    modes: Optional[List[str]] = None,
    env: Optional[Dict[str, str]] = None,
) -> dict:
    """Build a policy step payload.

    Args:
        label (str): Step label.
        command (List[str]): CLI command components.
        requires (Optional[List[str]]): List of prerequisite step labels.
        modes (Optional[List[str]]): List of supported policy modes.
        env (Optional[Dict[str, str]]): Step-specific environment variables.

    Returns:
        dict: Policy step payload.
    """
    return build_policy_step(
        label=label,
        command=command,
        requires=requires,
        modes=modes,
        env=env,
    )


def _classify_step_group(step: dict) -> str:
    """Classify one policy step into a stable logical group.

    Args:
        step (dict): Policy step configuration.

    Returns:
        str: Logical group key.
    """
    label = str(step.get('label', '') or '').lower()
    command = ' '.join(str(item) for item in (step.get('command') or ())).lower()
    requires = {str(item).lower() for item in (step.get('requires') or ())}

    if 'mcp' in label or 'di_effect_tooling.mcp' in command:
        return 'mcp_runtime'
    if 'work-tracking' in label or 'work_tracking' in command or 'youtrack' in command:
        return 'work_tracking'
    if 'spec delta' in label or 'openspec' in command or 'check_spec_deltas' in command:
        return 'spec_workflow'
    if 'pre-commit' in label or 'dependency' in label or 'requirements' in command:
        return 'dependencies'
    if 'pyproject' in command or 'optional extras' in label:
        return 'dependencies'
    if 'cli' in label or 'di_effect_cli' in command:
        return 'cli_surface'
    if (
        'markdown' in label
        or 'doc ' in label
        or 'docs' in label
        or 'mermaid' in label
        or 'adr' in label
    ):
        return 'docs'
    if any(token in label for token in ('ruff', 'mypy', 'ty', 'pydoclint', 'docstring', 'py36')):
        return 'python_quality'
    if {'python', 'pyproject'} & requires:
        return 'python_quality'
    if 'bandit' in label or 'pip-audit' in label or 'resource' in label:
        return 'security'
    if {'resources'} & requires:
        return 'security'
    if 'generate ' in label or 'audit ' in label or 'report' in label or 'scorecard' in label:
        return 'reporting'
    if {'governance_reporting'} & requires:
        return 'reporting'
    if any(
        token in label
        for token in (
            'layout',
            'imports',
            'visibility',
            'artifact',
            'module',
            'tool-stack',
            'var ',
            'cross-platform',
            'ci template',
            'hosted ci',
            'config',
            'tools state',
            'test layout',
        )
    ):
        return 'repo_structure'
    if {'config', 'scripts', 'tests', 'tools'} & requires:
        return 'repo_structure'
    if any(token in label for token in ('policy', 'governance', 'section ', 'format selection')):
        return 'governance'
    if {'policy', 'planning'} & requires:
        return 'governance'
    if {'docs', 'docs_ssot', 'docs_ssot_md', 'docs_ssot_adr', 'markdown'} & requires:
        return 'docs'
    if {'requirements', 'packages'} & requires:
        return 'dependencies'
    if any(token in label for token in ('validate', 'export', 'sync')):
        return 'bootstrap'
    return 'misc'


def _attach_step_groups(steps: List[dict]) -> List[dict]:
    """Attach group metadata and return steps sorted by strict group order.

    Args:
        steps (List[dict]): Raw policy steps.

    Returns:
        List[dict]: Grouped and sorted policy steps.
    """
    grouped: List[dict] = []
    for index, raw_step in enumerate(steps):
        step = dict(raw_step)
        group_key = _classify_step_group(step)
        step['group'] = _GROUP_LABELS.get(group_key, _GROUP_LABELS['misc'])
        step['group_key'] = group_key
        step['group_order'] = _GROUP_INDEX.get(group_key, _GROUP_INDEX['misc'])
        step['sequence'] = index
        grouped.append(step)
    return sorted(grouped, key=lambda step: (int(step['group_order']), int(step['sequence'])))


def _should_run_step(
    step: dict,
    *,
    changed_only: bool,
    flags: Dict[str, bool],
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> bool:
    """Resolve whether a step should execute for current scope.

    Args:
        step (dict): Policy step configuration.
        changed_only (bool): Whether to run in changed-only mode.
        flags (Dict[str, bool]): Governance change flags.
        changed_files (Optional[List[str]]): List of changed files.
        policy_mode (str): Active policy mode.

    Returns:
        bool: True if the step should run.
    """
    return should_run_policy_step(
        step,
        changed_only=changed_only,
        flags=flags,
        changed_files=changed_files,
        policy_mode=policy_mode,
    )


def _build_step_env(
    label: str,
    env: Dict[str, str],
    *,
    policy_mode: str,
    step: Optional[dict] = None,
) -> Dict[str, str]:
    """Return environment for a specific policy step.

    Args:
        label (str): Step label.
        env (Dict[str, str]): Base environment.
        policy_mode (str): Active policy mode.
        step (Optional[dict]): Step configuration.

    Returns:
        Dict[str, str]: Resolved step environment.
    """
    return resolve_step_env(
        label=label,
        env=env,
        policy_mode=policy_mode,
        fast_modes=FAST_POLICY_MODES,
        fast_env_overrides=FAST_STEP_ENV_OVERRIDES,
        clear_pythonpath_labels=CLEAR_PYTHONPATH_LABELS,
        step_env_overrides=(step or {}).get('env'),
    )

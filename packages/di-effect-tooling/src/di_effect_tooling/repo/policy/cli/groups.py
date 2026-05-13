"""Policy gate grouping rules for CLI list and execution output."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Set
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_GROUP_ORDER: Tuple[str, ...] = (
    'bootstrap',
    'repo_structure',
    'dependencies',
    'python_quality',
    'cli_surface',
    'docs',
    'spec_workflow',
    'mcp_runtime',
    'work_tracking',
    'resources',
    'security',
    'governance',
    'reporting',
    'misc',
)
_GROUP_LABELS = {
    'bootstrap': 'Bootstrap/Sync',
    'repo_structure': 'Repository Structure',
    'dependencies': 'Dependency & Metadata',
    'python_quality': 'Python Quality',
    'cli_surface': 'CLI Surface',
    'docs': 'Docs & Markdown',
    'spec_workflow': 'Spec Workflow',
    'mcp_runtime': 'MCP Runtime',
    'work_tracking': 'Work Tracking',
    'resources': 'Resource Contracts',
    'security': 'Security',
    'governance': 'Governance',
    'reporting': 'Reports & Audits',
    'misc': 'Misc',
}
_GROUP_INDEX = {name: idx for idx, name in enumerate(_POLICY_GROUP_ORDER)}
_GROUP_RULES: Tuple[dict, ...] = (
    {
        'group': 'mcp_runtime',
        'label_tokens': ('mcp',),
        'command_tokens': ('di_effect_tooling.mcp',),
    },
    {
        'group': 'work_tracking',
        'label_tokens': ('work-tracking',),
        'command_tokens': ('work_tracking', 'gitlab', 'control_plane'),
    },
    {
        'group': 'spec_workflow',
        'label_tokens': ('spec delta',),
        'command_tokens': ('openspec', 'check_spec_deltas'),
    },
    {
        'group': 'governance',
        'label_tokens': ('convergence', 'closure'),
    },
    {
        'group': 'dependencies',
        'label_tokens': ('pre-commit', 'dependency', 'optional extras'),
        'command_tokens': ('requirements', 'pyproject'),
        'requires': ('requirements', 'packages'),
    },
    {
        'group': 'cli_surface',
        'label_tokens': ('cli',),
        'command_tokens': ('di_effect_cli',),
    },
    {
        'group': 'docs',
        'label_tokens': ('markdown', 'doc ', 'docs', 'mermaid', 'adr', 'dec'),
        'requires': (
            'docs',
            'docs_ssot',
            'docs_ssot_md',
            'docs_ssot_adr',
            'docs_ssot_dec',
            'markdown',
        ),
    },
    {
        'group': 'python_quality',
        'label_tokens': ('ruff', 'mypy', 'ty', 'pydoclint', 'docstring', 'py36'),
        'requires': ('python', 'pyproject'),
    },
    {
        'group': 'resources',
        'label_tokens': ('resource',),
        'requires': ('resources',),
    },
    {
        'group': 'security',
        'label_tokens': ('bandit', 'pip-audit'),
    },
    {
        'group': 'reporting',
        'label_tokens': ('generate ', 'audit ', 'report', 'scorecard'),
        'requires': ('governance_reporting',),
    },
    {
        'group': 'repo_structure',
        'label_tokens': (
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
        ),
        'requires': ('config', 'tests', 'tools'),
    },
    {
        'group': 'governance',
        'label_tokens': ('policy', 'governance', 'section ', 'format selection'),
        'requires': ('policy', 'planning'),
    },
    {
        'group': 'bootstrap',
        'label_tokens': ('validate', 'export', 'sync'),
    },
)

# ============================================================================
# Private Helpers
# ============================================================================


def _attach_step_groups(steps: List[dict]) -> List[dict]:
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


def _classify_step_group(step: dict) -> str:
    label = str(step.get('label', '') or '').lower()
    command = ' '.join(str(item) for item in (step.get('command') or ())).lower()
    requires = {str(item).lower() for item in (step.get('requires') or ())}
    for rule in _GROUP_RULES:
        if _matches_group_rule(label=label, command=command, requires=requires, rule=rule):
            return str(rule['group'])
    if any(token in label for token in ('validate', 'export', 'sync')):
        return 'bootstrap'
    return 'misc'


def _matches_group_rule(
    *,
    label: str,
    command: str,
    requires: Set[str],
    rule: dict,
) -> bool:
    return (
        _contains_any(label, tuple(rule.get('label_tokens', ())))
        or _contains_any(command, tuple(rule.get('command_tokens', ())))
        or bool(requires & set(rule.get('requires', ())))
    )


def _contains_any(text: str, tokens: Tuple[str, ...]) -> bool:
    return any(token in text for token in tokens)

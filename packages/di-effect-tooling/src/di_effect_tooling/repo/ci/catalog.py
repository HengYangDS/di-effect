"""Canonical catalog and target discovery for external quality tools.

Responsibility: Define mature external-tool metadata and resolve repo-scoped targets.
Usage: Import from scripts, generators, and audits that need shared external-tool facts.
Boundary: Read repository paths only; no command execution or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from copy import deepcopy
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

QUALITY_EXTERNAL_TOOL_CATALOG = (
    {
        'name': 'actionlint',
        'category': 'linter',
        'target_kind': 'github-workflows',
        'target_selector': 'workflow',
        'auto_fix': False,
        'runtime_probe': True,
        'entrypoints': (
            'di_effect_tooling.repo.ci.pipeline.control',
            'di_effect_tooling.repo.ci.quality.cli.advisory',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: GitHub workflow lint skipped (no workflow targets).',
            'unavailable': 'Advisory: GitHub workflow lint skipped (actionlint unavailable).',
        },
        'advisory': {
            'mode': 'aggregate_paths',
            'label': 'Advisory: GitHub workflow lint',
            'failure_name': 'actionlint',
            'command_prefix': ('actionlint',),
            'target_mode': 'absolute',
        },
    },
    {
        'name': 'glab',
        'category': 'validator',
        'target_kind': 'gitlab-pipelines',
        'target_selector': 'gitlab-ci',
        'auto_fix': False,
        'runtime_probe': True,
        'entrypoints': (
            'di_effect_tooling.repo.ci.gitlab_validation',
            'di_effect_tooling.repo.ci.emulation.gitlab_local',
            'di_effect_tooling.repo.ci.pipeline.control',
            'di_effect_tooling.repo.ci.quality.cli.advisory',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: GitLab CI validation skipped (no pipeline targets).',
            'unavailable': 'Advisory: GitLab CI validation skipped (glab unavailable).',
        },
        'advisory': {
            'mode': 'gitlab_validation',
            'label_template': 'Advisory: GitLab CI validation ({target})',
            'failure_name_template': 'gitlab-ci-validate:{target}',
            'validator': 'glab',
            'dry_run': True,
            'include_jobs': True,
            'ref': '',
            'extra_args': (),
        },
    },
    {
        'name': 'hadolint',
        'category': 'linter',
        'target_kind': 'dockerfiles',
        'target_selector': 'dockerfile',
        'auto_fix': False,
        'runtime_probe': True,
        'entrypoints': (
            'di_effect_tooling.repo.ci.pipeline.control',
            'di_effect_tooling.repo.ci.quality.cli.advisory',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: Dockerfile lint skipped (no Dockerfile targets).',
            'unavailable': 'Advisory: Dockerfile lint skipped (hadolint unavailable).',
        },
        'advisory': {
            'mode': 'per_target_paths',
            'label_template': 'Advisory: Dockerfile lint ({target})',
            'failure_name_template': 'hadolint:{target}',
            'command_prefix': ('hadolint',),
            'target_mode': 'absolute',
        },
    },
    {
        'name': 'shfmt',
        'category': 'formatter',
        'target_kind': 'shell-scripts',
        'target_selector': 'shell',
        'auto_fix': True,
        'runtime_probe': True,
        'entrypoints': (
            'di_effect_tooling.repo.ci.pipeline.control',
            'di_effect_tooling.repo.ci.quality.cli.advisory',
        ),
        'skip_messages': {
            'no_targets': 'Advisory: shell format drift skipped (no shell targets).',
            'unavailable': 'Advisory: shell format drift skipped (shfmt unavailable).',
        },
        'advisory': {
            'mode': 'aggregate_paths',
            'label': 'Advisory: shell format drift',
            'failure_name': 'shfmt',
            'command_prefix': ('shfmt', '-d'),
            'target_mode': 'absolute',
        },
    },
)
DEFAULT_GITLAB_PIPELINE_FILES = (
    Path('.gitlab-ci.yml'),
    Path('.config/ci/gitlab-ci.local.yml'),
    Path('.config/ci/gitlab-ci.local.matrix.yml'),
)

# ============================================================================
# Public API
# ============================================================================


def list_workflow_style_targets(root: Path) -> List[Path]:
    """List repo-relative GitHub workflow files for style and audit checks."""
    workflows_dir = root / '.github' / 'workflows'
    if not workflows_dir.exists():
        return []
    seen: Set[str] = set()
    targets: List[Path] = []
    for pattern in ('*.yml', '*.yaml'):
        for path in workflows_dir.glob(pattern):
            _append_repo_relative_target(targets, seen, root=root, path=path)
    return sorted(targets)


def list_shell_style_targets(root: Path) -> List[Path]:
    """List repo-relative shell-script targets for style and audit checks."""
    seen: Set[str] = set()
    targets: List[Path] = []
    for base in (root / 'tools',):
        if not base.exists():
            continue
        for path in base.rglob('*.sh'):
            if not path.is_file():
                continue
            rel = path.resolve().relative_to(root)
            rel_text = rel.as_posix()
            if not (rel_text.startswith('tools/') and '/bin/' in rel_text):
                continue
            if rel_text in seen:
                continue
            seen.add(rel_text)
            targets.append(rel)
    return sorted(targets)


def list_dockerfile_style_targets(root: Path) -> List[Path]:
    """List repo-relative Dockerfile targets for style and audit checks."""
    tools_dir = root / 'tools'
    if not tools_dir.exists():
        return []
    seen: Set[str] = set()
    targets: List[Path] = []
    for path in tools_dir.rglob('Dockerfile*'):
        _append_repo_relative_target(targets, seen, root=root, path=path)
    return sorted(targets)


def list_gitlab_ci_targets(root: Path) -> List[Path]:
    """List repo-relative GitLab CI pipeline targets that exist."""
    targets: List[Path] = []
    for rel in DEFAULT_GITLAB_PIPELINE_FILES:
        if (root / rel).exists():
            targets.append(rel)
    return targets


def selector_targets(root: Path, selector: str) -> List[Path]:
    """Return targets for one external-tool selector token."""
    if selector == 'workflow':
        return list_workflow_style_targets(root)
    if selector == 'shell':
        return list_shell_style_targets(root)
    if selector == 'dockerfile':
        return list_dockerfile_style_targets(root)
    if selector == 'gitlab-ci':
        return list_gitlab_ci_targets(root)
    return []


def external_quality_tool_names() -> Tuple[str, ...]:
    """Return stable external-quality tool names in canonical order."""
    return tuple(str(item['name']) for item in QUALITY_EXTERNAL_TOOL_CATALOG)


def external_quality_tool_definition(name: str) -> Dict[str, object]:
    """Return one external-quality tool definition by name."""
    normalized = str(name or '').strip().lower()
    for item in QUALITY_EXTERNAL_TOOL_CATALOG:
        if str(item.get('name') or '').strip().lower() == normalized:
            return mapping_or_empty(deepcopy(item))
    return {}


def external_quality_tool_catalog(root: Optional[Path] = None) -> List[Dict[str, object]]:
    """Return external-quality tool metadata with optional target enrichment."""
    rows: List[Dict[str, object]] = []
    for item in QUALITY_EXTERNAL_TOOL_CATALOG:
        item_map = mapping_or_empty(item)
        target_selector = str(item_map.get('target_selector') or '')
        row: Dict[str, object] = {
            'name': str(item_map.get('name') or ''),
            'category': str(item_map.get('category') or ''),
            'target_kind': str(item_map.get('target_kind') or ''),
            'target_selector': target_selector,
            'auto_fix': bool(item_map.get('auto_fix')),
            'runtime_probe': bool(item_map.get('runtime_probe')),
            'entrypoints': string_sequence(item_map.get('entrypoints')),
        }
        if root is not None:
            targets = selector_targets(root, target_selector)
            row['targets'] = [path.as_posix() for path in targets]
            row['target_count'] = len(targets)
            row['sample_targets'] = [path.as_posix() for path in targets[:5]]
        rows.append(row)
    return rows


# ============================================================================
# Private Helpers
# ============================================================================


def _append_repo_relative_target(
    targets: List[Path],
    seen: Set[str],
    *,
    root: Path,
    path: Path,
) -> None:
    if not path.is_file():
        return
    rel = path.resolve().relative_to(root)
    rel_text = rel.as_posix()
    if rel_text in seen:
        return
    seen.add(rel_text)
    targets.append(rel)

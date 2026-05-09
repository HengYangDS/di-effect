"""Text-target helpers for scoped policy checks.

Responsibility: Collect markdown or text targets and enforce inline-argument budgets.
Usage: Import from policy step builders that need markdown, BOM, or target-budget logic.
Boundary: Pure target selection only; step assembly and execution stay in catalog modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

import di_effect_tooling.repo.policy.scope.change_flags as policy_change_flags
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.repo.policy.model.constants import MAX_INLINE_TARGETS
from di_effect_tooling.repo.policy.model.constants import MAX_INLINE_TARGETS_LEN
from di_effect_tooling.repo.policy.model.constants import POLICY_CHANGES_MD_ENV

# ============================================================================
# Types and Constants
# ============================================================================

_GUIDELINES_LINK_SKIP_PREFIXES = (
    'docs/',
    'var/',
    '.git/',
    '.idea/',
    'tools/',
    'venvs/',
    '.venv/',
    'venv/',
    'build/',
    'dist/',
    '.build/',
)

# ============================================================================
# Public API
# ============================================================================


def collect_markdown_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Markdown targets."""
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.lower().endswith('.md'):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def collect_guidelines_link_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed markdown files relevant to the guidelines-link audit."""
    markdown_targets = collect_markdown_targets(root, changed_files)
    return [
        path for path in markdown_targets if not path.startswith(_GUIDELINES_LINK_SKIP_PREFIXES)
    ]


def include_changes_markdown(policy_mode: str) -> bool:
    """Return whether OpenSpec change markdown should be included."""
    return get_env_bool(
        POLICY_CHANGES_MD_ENV,
        default=policy_mode in ('full', 'scheduled'),
    )


def filter_markdown_targets(markdown_targets: List[str], *, include_changes: bool) -> List[str]:
    """Filter markdown targets according to include-changes policy."""
    if include_changes:
        return markdown_targets
    return [path for path in markdown_targets if not path.startswith('openspec/changes/')]


def collect_bom_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return text files selected for BOM checks."""
    if not changed_files:
        return []
    normalized = policy_change_flags._normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not policy_change_flags._is_text_path(path):
            continue
        try:
            full_path = (root / Path(path)).resolve()
        except OSError:
            full_path = root / Path(path)
        if not full_path.exists() or not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def should_inline_targets(targets: List[str]) -> bool:
    """Return whether provided targets should be passed inline in a CLI command."""
    if not targets:
        return True
    total_len = sum(len(path) for path in targets) + len(targets) * 2
    return not (len(targets) > MAX_INLINE_TARGETS or total_len > MAX_INLINE_TARGETS_LEN)

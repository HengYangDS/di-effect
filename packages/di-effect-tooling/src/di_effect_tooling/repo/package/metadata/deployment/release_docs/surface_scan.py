"""Release-doc surface scans for package deployment metadata.

Responsibility: scan tracked release-doc files against path rules and release-hub freshness requirements.
Usage: import from release-doc issue composition or focused release-doc scan tests.
Boundary: file reading and issue collection only; path-rule definitions live in `surface_rules`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_HUB_PATH

from .discovery import _extract_release_hub_current_example_target
from .discovery import _latest_versioned_release_notes_path
from .discovery import _target_paths
from .package_impact.summary import collect_package_impact_summary_link_issues
from .surface_rules import _collect_release_bump_semantic_issues
from .surface_rules import _forbidden_patterns_for_path
from .surface_rules import _ordered_tokens_for_path
from .surface_rules import _required_tokens_for_path

# ============================================================================
# Public API
# ============================================================================


def collect_release_doc_contract_issues(root: Path) -> List[str]:
    """Collect direct release-doc surface issues from tracked target files."""
    issues: List[str] = []
    for rel_path in _target_paths(root):
        issues.extend(_scan_target_file(root, rel_path))
    return issues


def collect_release_hub_current_example_issues(root: Path) -> List[str]:
    """Validate release hub README points its current example at the latest release-notes file."""
    issue = _current_example_drift_issue(root)
    if issue is None:
        return []
    return [issue]


# ============================================================================
# Private Helpers
# ============================================================================


def _current_example_drift_issue(root: Path) -> Optional[str]:
    latest_rel_path = _latest_versioned_release_notes_path(root)
    if latest_rel_path is None:
        return None

    readme_rel_path = PACKAGE_RELEASE_HISTORY_HUB_PATH
    readme_path = root / readme_rel_path
    if not readme_path.is_file():
        return None

    readme_text = read_text(readme_path, encoding='utf-8')
    target = _extract_release_hub_current_example_target(readme_text)
    latest_name = Path(latest_rel_path).name
    if target is None:
        return f'{readme_rel_path}: current example must link latest versioned release notes file {latest_name}'
    if target == latest_name:
        return None
    return f'{readme_rel_path}: current example points to {target} but latest versioned release notes file is {latest_name}'


def _scan_target_file(root: Path, rel_path: str) -> List[str]:
    path = root / rel_path
    if not path.is_file():
        return [f'missing target file: {rel_path}']

    text = read_text(path, encoding='utf-8')
    issues = _required_token_issues(rel_path, text)
    issues.extend(_forbidden_pattern_issues(rel_path, text))
    issues.extend(_ordered_token_issues(rel_path, text))
    issues.extend(_collect_release_bump_semantic_issues(rel_path, text))
    issues.extend(collect_package_impact_summary_link_issues(root, rel_path, text))
    return issues


def _required_token_issues(rel_path: str, text: str) -> List[str]:
    issues: List[str] = []
    normalized = _normalize_contract_text(text)
    for token in _required_tokens_for_path(rel_path):
        if _normalize_contract_text(token) in normalized:
            continue
        issues.append(f'{rel_path}: missing required contract token {token!r}')
    return issues


def _forbidden_pattern_issues(rel_path: str, text: str) -> List[str]:
    issues: List[str] = []
    for pattern, label in _forbidden_patterns_for_path(rel_path):
        if pattern.search(text):
            issues.append(f'{rel_path}: forbidden deployment surface {label}')
    return issues


def _ordered_token_issues(rel_path: str, text: str) -> List[str]:
    issues: List[str] = []
    for first, second in _ordered_tokens_for_path(rel_path):
        if first not in text or second not in text:
            continue
        if text.index(first) < text.index(second):
            continue
        issues.append(f'{rel_path}: release guidance must position {first!r} before {second!r}')
    return issues


def _normalize_contract_text(text: str) -> str:
    return ' '.join(text.split())

"""Release-doc surface rules for package deployment metadata.

Responsibility: define release-doc path rules and semantic guidance checks for tracked surfaces.
Usage: import from sibling release-doc scan modules or focused tests.
Boundary: rule selection and semantic text analysis only; file discovery and scanning live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Dict
from typing import List
from typing import Pattern
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.artifact_defaults import PACKAGE_ARTIFACTS_ROOT
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import (
    PACKAGE_RELEASE_HISTORY_HUB_ONLY_SURFACE_TOKEN,
)
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_HUB_PATH
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

from .discovery import _is_versioned_release_notes_path

# ============================================================================
# Types and Constants
# ============================================================================

_RELEASE_BUMP_COMMAND = build_command_plane_tool_text('docs.release.bump')
_RELEASE_BUMP_VERSION_COMMAND = build_command_plane_tool_text(
    'docs.release.bump',
    '<version-or-part>',
)
_RELEASE_PREPARE_COMMAND = build_command_plane_tool_text('docs.release.prepare')
_RELEASE_PREPARE_SEMVER_COMMAND = build_command_plane_tool_text(
    'docs.release.prepare',
    '<semver>',
)
_RELEASE_SCAFFOLD_COMMAND = build_command_plane_tool_text('docs.release.scaffold')
_PACKAGE_BUILD_COMMAND = build_command_plane_tool_text('repo.package.build')
_PACKAGE_DEPLOYMENT_CONTRACT_COMMAND = build_command_plane_tool_text(
    'repo.package.deployment-contract'
)
VERSIONED_RELEASE_NOTES_FORBIDDEN_PATTERNS: Tuple[Tuple[Pattern[str], str], ...] = (
    (re.compile(r'packages/.+/dist/'), 'noncanonical package dist/ artifact path'),
    (re.compile(r'git\+[^\s`]+#subdirectory=packages/'), 'git subdirectory package install'),
    (re.compile(r'pip install -e packages/'), 'editable package install in release surface'),
)
_NONCANONICAL_RELEASE_SCRIPTS_GUIDANCE = (
    re.compile(r'(?:python\s+-m\s+)?scripts\.docs\.release\.(?:bump|prepare|scaffold)\b'),
    'noncanonical scripts release command guidance',
)
_NONCANONICAL_RELEASE_BUILD_MODULE_GUIDANCE = (
    re.compile(r'python\s+-m\s+di_effect_tooling\.repo\.package\.build\.control\b'),
    'noncanonical module package-build guidance',
)
_NONCANONICAL_RELEASE_CONTRACT_MODULE_GUIDANCE = (
    re.compile(r'python\s+-m\s+di_effect_tooling\.repo\.package\.cli\.metadata\.deployment\b'),
    'noncanonical module deployment-contract guidance',
)
_NONCANONICAL_RELEASE_MARKDOWN_LINT_MODULE_GUIDANCE = (
    re.compile(r'python\s+-m\s+di_effect_tooling\.docs\.quality\.markdown\.lint_runtime\b'),
    'noncanonical module markdown-lint guidance',
)
FORBIDDEN_PATTERNS_BY_PATH: Dict[str, Tuple[Tuple[Pattern[str], str], ...]] = {
    'docs/guides/reference/package-metadata-policy.md': (_NONCANONICAL_RELEASE_SCRIPTS_GUIDANCE,),
    'docs/guides/reference/runbook-registry.md': (
        _NONCANONICAL_RELEASE_SCRIPTS_GUIDANCE,
        _NONCANONICAL_RELEASE_BUILD_MODULE_GUIDANCE,
        _NONCANONICAL_RELEASE_CONTRACT_MODULE_GUIDANCE,
        _NONCANONICAL_RELEASE_MARKDOWN_LINT_MODULE_GUIDANCE,
        (re.compile(r'packages/.+/dist/'), 'noncanonical package dist/ artifact path'),
        (re.compile(r'git\+[^\s`]+#subdirectory=packages/'), 'git subdirectory package install'),
    ),
    PACKAGE_RELEASE_HISTORY_HUB_PATH: (
        _NONCANONICAL_RELEASE_SCRIPTS_GUIDANCE,
        _NONCANONICAL_RELEASE_BUILD_MODULE_GUIDANCE,
    ),
    'docs/operations/release/gitlab-release-guide.md': (
        _NONCANONICAL_RELEASE_SCRIPTS_GUIDANCE,
        _NONCANONICAL_RELEASE_BUILD_MODULE_GUIDANCE,
        _NONCANONICAL_RELEASE_CONTRACT_MODULE_GUIDANCE,
        _NONCANONICAL_RELEASE_MARKDOWN_LINT_MODULE_GUIDANCE,
        (re.compile(r'packages/.+/dist/'), 'noncanonical package dist/ artifact path'),
        (re.compile(r'git\+[^\s`]+#subdirectory=packages/'), 'git subdirectory package install'),
        (re.compile(r'pip install -e packages/'), 'editable package install in release surface'),
        (
            re.compile(r'release-notes-v\d+\.\d+\.\d+\.md'),
            'concrete versioned release notes path in generic release guide',
        ),
        (
            re.compile(r'di-effect v\d+\.\d+\.\d+'),
            'concrete release title in generic release guide',
        ),
    ),
}
VERSIONED_RELEASE_NOTES_REQUIRED_TOKENS = (
    PACKAGE_ARTIFACTS_ROOT,
    PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING,
)
REQUIRED_TOKENS_BY_PATH: Dict[str, Tuple[str, ...]] = {
    'docs/guides/reference/runbook-registry.md': (
        _RELEASE_BUMP_VERSION_COMMAND,
        _RELEASE_PREPARE_SEMVER_COMMAND,
        _PACKAGE_BUILD_COMMAND,
        _PACKAGE_DEPLOYMENT_CONTRACT_COMMAND,
        PACKAGE_ARTIFACTS_ROOT,
    ),
    'docs/guides/reference/package-metadata-policy.md': (_RELEASE_BUMP_VERSION_COMMAND,),
    PACKAGE_RELEASE_HISTORY_HUB_PATH: (
        _RELEASE_BUMP_COMMAND,
        _RELEASE_PREPARE_COMMAND,
        _PACKAGE_BUILD_COMMAND,
        PACKAGE_ARTIFACTS_ROOT,
        PACKAGE_RELEASE_HISTORY_HUB_ONLY_SURFACE_TOKEN,
        PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING,
    ),
    PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH: (
        '## [Unreleased]',
        PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING,
    ),
    'docs/operations/release/gitlab-release-guide.md': (
        _RELEASE_BUMP_COMMAND,
        _RELEASE_PREPARE_COMMAND,
        _PACKAGE_BUILD_COMMAND,
        _PACKAGE_DEPLOYMENT_CONTRACT_COMMAND,
        PACKAGE_ARTIFACTS_ROOT,
        'build_manifest.json',
        PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING,
        _RELEASE_SCAFFOLD_COMMAND,
        'release-notes-v<semver>.md',
        'di-effect v<semver>',
        'v<semver>',
    ),
}
RELEASE_BUMP_SEMANTIC_CONCEPTS_BY_PATH: Dict[
    str,
    Tuple[Tuple[str, Tuple[str, ...]], ...],
] = {
    'docs/guides/reference/runbook-registry.md': (
        (
            'package version alignment',
            ('project.version', 'tracked package versions', 'release versions', 'package versions'),
        ),
        (
            'internal dependency floor alignment',
            ('dependency floors', 'dependency floor', 'di-effect-*>=x.y.z'),
        ),
        (
            '`requirements.txt` regeneration',
            ('requirements.txt', 'package requirements', 'packages/*/requirements.txt'),
        ),
    ),
    'docs/guides/reference/package-metadata-policy.md': (
        (
            'package version alignment',
            ('project.version', 'tracked package versions', 'release versions', 'package versions'),
        ),
        (
            'internal dependency floor alignment',
            ('dependency floors', 'dependency floor', 'di-effect-*>=x.y.z'),
        ),
        (
            '`requirements.txt` regeneration',
            ('requirements.txt', 'package requirements', 'packages/*/requirements.txt'),
        ),
    ),
    PACKAGE_RELEASE_HISTORY_HUB_PATH: (
        (
            'package version alignment',
            ('project.version', 'tracked package versions', 'release versions', 'package versions'),
        ),
        (
            'internal dependency floor alignment',
            ('dependency floors', 'dependency floor', 'di-effect-*>=x.y.z'),
        ),
        (
            '`requirements.txt` regeneration',
            ('requirements.txt', 'package requirements', 'packages/*/requirements.txt'),
        ),
    ),
    'docs/operations/release/gitlab-release-guide.md': (
        (
            'package version alignment',
            ('project.version', 'tracked package versions', 'release versions', 'package versions'),
        ),
        (
            'internal dependency floor alignment',
            ('dependency floors', 'dependency floor', 'di-effect-*>=x.y.z'),
        ),
        (
            '`requirements.txt` regeneration',
            ('requirements.txt', 'package requirements', 'packages/*/requirements.txt'),
        ),
    ),
}
ORDERED_TOKENS_BY_PATH: Dict[str, Tuple[Tuple[str, str], ...]] = {
    'docs/guides/reference/runbook-registry.md': (
        (_RELEASE_BUMP_COMMAND, _RELEASE_PREPARE_COMMAND),
    ),
    PACKAGE_RELEASE_HISTORY_HUB_PATH: (
        (_RELEASE_BUMP_COMMAND, _RELEASE_PREPARE_COMMAND),
        (_RELEASE_PREPARE_COMMAND, _RELEASE_SCAFFOLD_COMMAND),
    ),
    'docs/operations/release/gitlab-release-guide.md': (
        (_RELEASE_PREPARE_COMMAND, _RELEASE_SCAFFOLD_COMMAND),
    ),
}
_RELEASE_BUMP_CONTEXT_MARKERS = (
    _RELEASE_BUMP_COMMAND,
    'packages/di-effect-tooling/src/di_effect_tooling/docs/release/bump.py',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _required_tokens_for_path(rel_path: str) -> Tuple[str, ...]:
    if _is_versioned_release_notes_path(rel_path):
        return VERSIONED_RELEASE_NOTES_REQUIRED_TOKENS
    return REQUIRED_TOKENS_BY_PATH.get(rel_path, ())


def _forbidden_patterns_for_path(rel_path: str) -> Tuple[Tuple[Pattern[str], str], ...]:
    if _is_versioned_release_notes_path(rel_path):
        return VERSIONED_RELEASE_NOTES_FORBIDDEN_PATTERNS
    return FORBIDDEN_PATTERNS_BY_PATH.get(rel_path, ())


def _ordered_tokens_for_path(rel_path: str) -> Tuple[Tuple[str, str], ...]:
    return ORDERED_TOKENS_BY_PATH.get(rel_path, ())


def _release_bump_semantic_concepts_for_path(
    rel_path: str,
) -> Tuple[Tuple[str, Tuple[str, ...]], ...]:
    return RELEASE_BUMP_SEMANTIC_CONCEPTS_BY_PATH.get(rel_path, ())


def _extract_release_bump_context(text: str, *, window: int = 4) -> str:
    lines = text.splitlines()
    indexes = [
        index
        for index, line in enumerate(lines)
        if any(marker in line.lower() for marker in _RELEASE_BUMP_CONTEXT_MARKERS)
    ]
    if not indexes:
        return ''

    selected: List[str] = []
    included: Set[int] = set()
    for index in indexes:
        start = max(0, index - window)
        end = min(len(lines), index + window + 1)
        for current in range(start, end):
            if current in included:
                continue
            included.add(current)
            selected.append(lines[current])
    return '\n'.join(selected).lower()


def _collect_release_bump_semantic_issues(rel_path: str, text: str) -> List[str]:
    concepts = _release_bump_semantic_concepts_for_path(rel_path)
    if not concepts:
        return []

    context = _extract_release_bump_context(text)
    if not context:
        return []

    issues: List[str] = []
    for label, alternatives in concepts:
        if any(alternative in context for alternative in alternatives):
            continue
        issues.append(f'{rel_path}: release.bump guidance must describe {label}')
    return issues

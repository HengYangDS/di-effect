"""Skill reference-navigation governance.

Responsibility: enforce progressive-disclosure reference contracts for tracked skills.
Usage: import from skill-activation contract checks when validating skill portfolio shape.
Boundary: reads skill Markdown and bundled reference files only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import read_text_lines

# ============================================================================
# Types and Constants
# ============================================================================

_INLINE_REFERENCE_MARKER = 'No bundled references'
_REFERENCE_FILE_RELATIVE_PARTS = 2
_REFERENCE_TOC_LINE_THRESHOLD = 100
_REFERENCE_TOC_HEADERS = (
    '## Contents',
    '## Table of Contents',
)
_REFERENCE_TOKEN_PATTERN = re.compile(r'references/[A-Za-z0-9_.\-/]+')

# ============================================================================
# Public API
# ============================================================================


def collect_reference_navigation_issues(root: Path) -> list[str]:
    """Collect issues for skill references, inline-only markers, and long-reference TOCs."""
    issues: list[str] = []
    for skill_dir in _iter_skill_dirs(root):
        skill_path = skill_dir / 'SKILL.md'
        skill_rel = _repo_relative(root, skill_path)
        skill_text = read_text(skill_path, encoding='utf-8')
        reference_files = _skill_reference_files(skill_dir)
        linked_reference_tokens = _reference_tokens(skill_text)
        reference_files_by_token = {
            _repo_relative(skill_dir, reference_file): reference_file
            for reference_file in reference_files
        }
        if reference_files:
            if '## References' not in skill_text:
                issues.append(f'{skill_rel}: reference-backed skill is missing ## References')
            for token, reference_file in reference_files_by_token.items():
                if token not in linked_reference_tokens and token not in skill_text:
                    issues.append(
                        f'{skill_rel}: missing navigation link to bundled reference {token!r}'
                    )
                issues.extend(
                    _reference_file_navigation_issues(
                        root,
                        skill_dir,
                        reference_file,
                    )
                )
            issues.extend(
                f'{skill_rel}: references missing bundled file {token!r}'
                for token in linked_reference_tokens
                if token not in reference_files_by_token
            )
            continue
        if '## References' not in skill_text or _INLINE_REFERENCE_MARKER not in skill_text:
            issues.append(
                f'{skill_rel}: inline-only skill must include ## References with '
                f'{_INLINE_REFERENCE_MARKER!r}'
            )
        issues.extend(
            f'{skill_rel}: references missing bundled file {token!r}'
            for token in linked_reference_tokens
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _reference_file_navigation_issues(
    root: Path,
    skill_dir: Path,
    reference_file: Path,
) -> list[str]:
    issues: list[str] = []
    reference_rel = _repo_relative(root, reference_file)
    skill_relative_parts = reference_file.relative_to(skill_dir).parts
    if len(skill_relative_parts) != _REFERENCE_FILE_RELATIVE_PARTS:
        issues.append(f'{reference_rel}: reference files must stay one level below references/')
    _, reference_lines = read_text_lines(reference_file, encoding='utf-8')
    if len(reference_lines) > _REFERENCE_TOC_LINE_THRESHOLD and not _has_reference_toc(
        reference_lines
    ):
        issues.append(
            f'{reference_rel}: reference files over {_REFERENCE_TOC_LINE_THRESHOLD} lines '
            'must include ## Contents or ## Table of Contents near the top'
        )
    return issues


def _has_reference_toc(reference_lines: Sequence[str]) -> bool:
    head = reference_lines[:30]
    return any(line.strip() in _REFERENCE_TOC_HEADERS for line in head)


def _skill_reference_files(skill_dir: Path) -> tuple[Path, ...]:
    references_dir = skill_dir / 'references'
    if not references_dir.is_dir():
        return ()
    return tuple(sorted(path for path in references_dir.rglob('*') if path.is_file()))


def _reference_tokens(text: str) -> set[str]:
    return {match.group(0).rstrip('.,);]') for match in _REFERENCE_TOKEN_PATTERN.finditer(text)}


def _iter_skill_dirs(root: Path) -> tuple[Path, ...]:
    skill_root = root / 'skills'
    if not skill_root.is_dir():
        return ()
    return tuple(
        skill_dir
        for skill_dir in sorted(skill_root.iterdir())
        if skill_dir.is_dir() and (skill_dir / 'SKILL.md').is_file()
    )


def _repo_relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()

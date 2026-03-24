"""Require spec deltas when code changes."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.spec_deltas_policy import CODE_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import IGNORED_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import SPEC_PREFIXES

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

OPEN_SPEC_PREFIXES = ('openspec/specs/', 'openspec/changes/')
OPEN_SPEC_CONTROL_NAMES = {'README.md', 'template.md'}

# ============================================================================
# Helpers
# ============================================================================


def _normalize_paths(paths: Iterable[str]) -> List[str]:
    """Normalize paths."""
    return [normalize_slash_path(path).lstrip('./') for path in paths]


def _has_prefix(
    paths: Iterable[str],
    prefixes: Iterable[str],
    *,
    ignore: Optional[Iterable[str]] = None,
) -> bool:
    """Return whether prefix."""
    ignore_prefixes = tuple(ignore or ())
    for path in paths:
        if ignore_prefixes and path.startswith(ignore_prefixes):
            continue
        if path.startswith(tuple(prefixes)):
            return True
    return False


def _is_archive_path(path: str) -> bool:
    """Return whether path is inside an archive directory."""
    return '/archive/' in path


def _validate_domain_spec(path: str, text: str) -> List[str]:
    """Validate a domain spec file uses the official Requirements/Scenarios format."""
    issues: List[str] = []
    h2_headings = re.findall(r'^##\s+(.+?)\s*$', text, flags=re.MULTILINE)
    if 'Purpose' not in h2_headings:
        issues.append(f'{path}: missing required ## Purpose section.')
    if 'Requirements' not in h2_headings:
        issues.append(f'{path}: missing required ## Requirements section.')
    has_requirement = bool(re.search(r'^###\s+Requirement:', text, flags=re.MULTILINE))
    has_scenario = bool(re.search(r'^####\s+Scenario:', text, flags=re.MULTILINE))
    if not has_requirement:
        issues.append(f'{path}: no ### Requirement: entries found.')
    issues.extend(_requirement_issues(path, text))
    if not has_scenario:
        issues.append(f'{path}: no #### Scenario: entries found.')
    return issues


def _validate_change_folder(folder: Path) -> List[str]:
    """Validate a change folder has the required artifacts."""
    issues: List[str] = []
    rel = normalize_slash_path(str(folder))
    for artifact in ('.openspec.yaml', 'proposal.md', 'tasks.md'):
        if not (folder / artifact).exists():
            issues.append(f'{rel}: missing required {artifact} artifact.')
    return issues


def _validate_delta_spec(path: str, text: str) -> List[str]:
    """Validate a delta spec inside a change folder uses ADDED/MODIFIED/REMOVED sections."""
    h2_headings = re.findall(r'^##\s+(.+?)\s*$', text, flags=re.MULTILINE)
    valid_sections = {'ADDED Requirements', 'MODIFIED Requirements', 'REMOVED Requirements'}
    found_delta = any(h in valid_sections for h in h2_headings)
    if not found_delta:
        return [
            f'{path}: delta spec should contain ## ADDED/MODIFIED/REMOVED Requirements sections.'
        ]
    return _requirement_issues(path, text)


def _requirement_issues(path: str, text: str) -> List[str]:
    """Return issues for requirement text that lacks MUST/SHALL language."""
    issues: List[str] = []
    requirement_pattern = re.compile(
        r'^###\s+Requirement:\s+.+?$'  # heading
        r'(?P<body>.*?)(?=^###\s+Requirement:|^##\s+|\Z)',
        flags=re.MULTILINE | re.DOTALL,
    )
    for match in requirement_pattern.finditer(text):
        body = match.group('body')
        requirement_text = ''
        for raw_line in body.splitlines():
            line = raw_line.strip()
            if not line or line.startswith('#### '):
                continue
            requirement_text = line
            break
        if not requirement_text:
            issues.append(f'{path}: requirement is missing descriptive text after the heading.')
            continue
        if 'MUST' not in requirement_text and 'SHALL' not in requirement_text:
            issues.append(
                f'{path}: requirement text must contain MUST or SHALL '
                f'(found: {requirement_text!r}).'
            )
    return issues


def _layout_issue(path: str) -> Optional[str]:
    """Return a layout issue when OpenSpec markdown is in an invalid location."""
    if not path.endswith('.md') or not path.startswith(OPEN_SPEC_PREFIXES):
        return None
    parts = path.split('/')
    name = Path(path).name
    if len(parts) == 3 and name in OPEN_SPEC_CONTROL_NAMES:
        return None
    if path.startswith('openspec/specs/'):
        if len(parts) == 4 and parts[2] not in ('archive',) and name == 'spec.md':
            return None
        if _is_archive_path(path):
            return None
        return (
            f'{path}: invalid spec location. '
            f'Domain specs must be at openspec/specs/<domain>/spec.md.'
        )
    if path.startswith('openspec/changes/'):
        if _is_archive_path(path):
            return None
        if len(parts) >= 4 and parts[2] == 'active':
            return (
                f'{path}: invalid change location. '
                f'Active changes must be at openspec/changes/<slug>/, not '
                f'openspec/changes/active/<slug>/.'
            )
        if len(parts) >= 3 and parts[2] not in OPEN_SPEC_CONTROL_NAMES:
            return None
        return None
    return None


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    changed = git_changed_files(root, base=None, head=None)
    if not changed:
        emit_line('No changed files detected.')
        return 0

    normalized = _normalize_paths(changed)
    spec_touched = _has_prefix(normalized, SPEC_PREFIXES)
    code_touched = _has_prefix(normalized, CODE_PREFIXES, ignore=IGNORED_PREFIXES)

    if not code_touched:
        emit_line('No code changes detected.')
        return 0

    if spec_touched:
        issues: List[str] = []

        for path in normalized:
            if not path.endswith('.md') or not path.startswith(OPEN_SPEC_PREFIXES):
                continue
            if _is_archive_path(path):
                continue

            layout = _layout_issue(path)
            if layout is not None:
                issues.append(layout)
                continue

            abs_path = root / path
            if not abs_path.exists():
                continue
            text = abs_path.read_text(encoding='utf-8')

            if path.startswith('openspec/specs/') and path.endswith('/spec.md'):
                issues.extend(_validate_domain_spec(path, text))
            elif path.startswith('openspec/changes/') and '/specs/' in path:
                issues.extend(_validate_delta_spec(path, text))

        change_folders = set()
        for path in normalized:
            if path.startswith('openspec/changes/') and not _is_archive_path(path):
                parts = path.split('/')
                if len(parts) >= 3 and parts[2] not in OPEN_SPEC_CONTROL_NAMES:
                    folder = root / parts[0] / parts[1] / parts[2]
                    if folder.is_dir():
                        change_folders.add(folder)

        for folder in change_folders:
            issues.extend(_validate_change_folder(folder))

        if issues:
            emit_line('OpenSpec validation failed.')
            for issue in issues:
                emit_line(f'- {issue}')
            return 1
        emit_line('Spec delta detected.')
        return 0

    emit_line('Spec delta required for code changes.')
    emit_line(
        'Create a change folder under openspec/changes/<slug>/ with proposal.md, '
        'or update a domain spec at openspec/specs/<domain>/spec.md.'
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())

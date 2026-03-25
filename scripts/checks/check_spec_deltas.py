"""Require OpenSpec capability deltas when code changes."""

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
from di_effect_tooling.repo.openspec_taxonomy import extract_subcapability_aliases
from di_effect_tooling.repo.openspec_taxonomy import extract_subcapability_registry
from di_effect_tooling.repo.openspec_taxonomy import live_capability_dirs
from di_effect_tooling.repo.openspec_taxonomy import missing_boundary_sections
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
VALID_DELTA_SECTIONS = {
    'ADDED Requirements',
    'MODIFIED Requirements',
    'REMOVED Requirements',
    'RENAMED Requirements',
}
RENAMED_SECTION_RE = re.compile(
    r'^##\s+RENAMED Requirements\s*$'
    r'(?P<body>.*?)(?=^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)
RENAMED_BLOCK_RE = re.compile(
    r'^###\s+Requirement:\s+.+?$'  # heading
    r'(?P<body>.*?)(?=^###\s+Requirement:|^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)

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


def _has_delta_specs(folder: Path) -> bool:
    """Return whether a change folder contains at least one delta spec."""
    specs_root = folder / 'specs'
    if not specs_root.is_dir():
        return False
    return any(path.is_file() for path in specs_root.rglob('spec.md'))


def _is_archive_path(path: str) -> bool:
    """Return whether path is inside an archive directory."""
    return '/archive/' in path


def _validate_capability_spec(path: str, text: str) -> List[str]:
    """Validate a live capability spec uses the official Requirements/Scenarios format."""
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


# Backward-compatible alias for older imports/tests.
_validate_domain_spec = _validate_capability_spec


def _validate_boundary_doc(path: str, text: str) -> List[str]:
    """Validate one live capability boundary doc."""
    issues: List[str] = []
    for section in missing_boundary_sections(text):
        issues.append(f'{path}: missing required ## {section} section.')
    if not extract_subcapability_registry(text):
        issues.append(f'{path}: Sub-capability Registry must declare at least one sub-capability.')
    return issues


def _live_boundary_doc_issues(root: Path) -> List[str]:
    """Validate all live boundary docs and global sub-capability uniqueness."""
    issues: List[str] = []
    owners = {}
    alias_owners = {}
    boundary_rows = []

    for capability_dir in live_capability_dirs(root):
        capability = capability_dir.name
        design_path = capability_dir / 'design.md'
        rel = normalize_slash_path(str(design_path.relative_to(root)))
        if not design_path.is_file():
            issues.append(f'{rel}: missing required live capability boundary doc.')
            continue

        text = design_path.read_text(encoding='utf-8')
        issues.extend(_validate_boundary_doc(rel, text))
        boundary_rows.append(
            (
                capability,
                rel,
                extract_subcapability_registry(text),
                extract_subcapability_aliases(text),
            )
        )

    for capability, _rel, subcapabilities, _aliases in boundary_rows:
        for subcapability in subcapabilities:
            previous = owners.get(subcapability)
            if previous is None:
                owners[subcapability] = capability
                continue
            if previous == capability:
                continue
            issues.append(
                'live sub-capability `{0}` is declared by multiple capabilities: '
                '`{1}` and `{2}`.'.format(subcapability, previous, capability)
            )

    for capability, rel, _subcapabilities, aliases in boundary_rows:
        for canonical, alias_values in aliases.items():
            for alias in alias_values:
                if alias == canonical:
                    issues.append(
                        '{0}: historical alias `{1}` must not duplicate its canonical '
                        'sub-capability label.'.format(rel, alias)
                    )
                    continue
                canonical_owner = owners.get(alias)
                if canonical_owner is not None:
                    issues.append(
                        '{0}: historical alias `{1}` collides with live canonical '
                        'sub-capability owned by `{2}`.'.format(rel, alias, canonical_owner)
                    )
                    continue
                previous_alias_owner = alias_owners.get(alias)
                current_alias_owner = (capability, canonical)
                if previous_alias_owner is None:
                    alias_owners[alias] = current_alias_owner
                    continue
                if previous_alias_owner == current_alias_owner:
                    continue
                issues.append(
                    '{0}: historical alias `{1}` is declared by multiple canonical '
                    'routes: `{2}/{3}` and `{4}/{5}`.'.format(
                        rel,
                        alias,
                        previous_alias_owner[0],
                        previous_alias_owner[1],
                        capability,
                        canonical,
                    )
                )
    return issues


def _validate_change_folder(folder: Path) -> List[str]:
    """Validate a change folder has the required artifacts."""
    issues: List[str] = []
    rel = normalize_slash_path(str(folder))
    for artifact in ('.openspec.yaml', 'proposal.md', 'tasks.md'):
        if not (folder / artifact).exists():
            issues.append(f'{rel}: missing required {artifact} artifact.')
    if not _has_delta_specs(folder):
        issues.append(f'{rel}: missing required spec delta under specs/<capability>/spec.md.')
    return issues


def _validate_delta_spec(path: str, text: str) -> List[str]:
    """Validate a delta spec inside a change folder."""
    h2_headings = re.findall(r'^##\s+(.+?)\s*$', text, flags=re.MULTILINE)
    found_delta = any(h in VALID_DELTA_SECTIONS for h in h2_headings)
    if not found_delta:
        return [
            (
                f'{path}: delta spec should contain '
                '## ADDED/MODIFIED/REMOVED/RENAMED Requirements sections.'
            )
        ]

    issues = _renamed_requirement_issues(path, text)
    text_without_renamed = RENAMED_SECTION_RE.sub('', text)
    issues.extend(_requirement_issues(path, text_without_renamed))
    return issues


def _renamed_requirement_issues(path: str, text: str) -> List[str]:
    """Return rename-block issues for delta specs."""
    issues: List[str] = []
    for match in RENAMED_SECTION_RE.finditer(text):
        body = match.group('body')
        blocks = list(RENAMED_BLOCK_RE.finditer(body))
        if not blocks:
            issues.append(f'{path}: renamed requirements section must include a requirement block.')
            continue
        for block in blocks:
            block_body = block.group('body')
            from_match = re.search(r'(?m)^-\s+FROM:\s+(.+?)\s*$', block_body)
            to_match = re.search(r'(?m)^-\s+TO:\s+(.+?)\s*$', block_body)
            if from_match is None or to_match is None:
                issues.append(
                    f'{path}: renamed requirements must provide both - FROM: and - TO: lines.'
                )
                continue
            if not from_match.group(1).strip() or not to_match.group(1).strip():
                issues.append(f'{path}: renamed requirement names must not be blank.')
    return issues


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
        if len(parts) == 4 and name in {'spec.md', 'design.md'} and parts[2] != 'archive':
            return None
        return (
            f'{path}: invalid spec location. '
            'Capability specs must be at openspec/specs/<capability>/spec.md and '
            'optional boundary docs at openspec/specs/<capability>/design.md.'
        )
    if path.startswith('openspec/changes/'):
        if _is_archive_path(path):
            return None
        if len(parts) >= 4 and parts[2] == 'active':
            return (
                f'{path}: invalid change location. '
                'Active changes must be at openspec/changes/<slug>/, not '
                'openspec/changes/active/<slug>/.'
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
                issues.extend(_validate_capability_spec(path, text))
            elif path.startswith('openspec/specs/') and path.endswith('/design.md'):
                issues.extend(_validate_boundary_doc(path, text))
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

        issues.extend(_live_boundary_doc_issues(root))

        if issues:
            emit_line('OpenSpec validation failed.')
            for issue in issues:
                emit_line(f'- {issue}')
            return 1
        emit_line('Spec delta detected.')
        return 0

    emit_line('Spec delta required for code changes.')
    emit_line(
        'Create a change folder under openspec/changes/<slug>/ with proposal.md, tasks.md, '
        'and a delta spec under specs/<capability>/spec.md, or update a live capability spec at '
        'openspec/specs/<capability>/spec.md.'
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())

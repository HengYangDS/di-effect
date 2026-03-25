"""Enforce OpenSpec active change completeness and proposal-capability consistency."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_change_routing import ProposalCapabilityEntry
from di_effect_tooling.repo.openspec_change_routing import active_change_dirs
from di_effect_tooling.repo.openspec_change_routing import parse_proposal_capability_sections
from di_effect_tooling.repo.openspec_dynamic_facets import load_dynamic_facet_axes
from di_effect_tooling.repo.openspec_dynamic_facets import validate_dynamic_facet_mapping
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CHANGES_DIR = 'openspec/changes'
REQUIRED_ARTIFACTS = ('.openspec.yaml', 'proposal.md', 'tasks.md')
CHECKBOX_DONE_RE = re.compile(r'(?m)^- \[x\] ')
CHECKBOX_TOTAL_RE = re.compile(r'(?m)^- \[[ x]\] ')
PROGRESS_RE = re.compile(r'(?m)^- Progress: (?P<done>\d+)/(?P<total>\d+) completed\s*$')
STATE_RE = re.compile(r'(?m)^- State: (?P<state>[^\r\n]+)\s*$')
PRIMARY_INVARIANT_RE = re.compile(
    r'primary invariant\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
REASON_RE = re.compile(
    r'reason\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
CHANGE_RE = re.compile(
    r'change\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
VIA_RE = re.compile(
    r'via\s*=\s*`?(?P<value>[a-z0-9][a-z0-9-]*)`?(?:\s*;|$)',
    re.IGNORECASE,
)

# ============================================================================
# Helpers
# ============================================================================


def _active_change_folders(root: Path) -> List[Path]:
    """Return all non-archive change folders (direct children only)."""
    return list(active_change_dirs(root))


def _infer_repo_root(folder: Path) -> Path:
    """Infer repo root from a real or test change folder path."""
    if folder.parent.name == 'changes' and folder.parent.parent.name == 'openspec':
        return folder.parent.parent.parent
    return folder.parent


def _existing_capabilities(root: Path) -> Set[str]:
    """Return live capability names under ``openspec/specs/``."""
    specs_root = root / 'openspec' / 'specs'
    if not specs_root.is_dir():
        return set()
    capabilities: Set[str] = set()
    for child in specs_root.iterdir():
        if not child.is_dir():
            continue
        if (child / 'spec.md').is_file():
            capabilities.add(child.name)
    return capabilities


def _delta_capabilities(folder: Path) -> Set[str]:
    """Return capability names referenced by delta specs in one change."""
    specs_root = folder / 'specs'
    if not specs_root.is_dir():
        return set()
    capabilities: Set[str] = set()
    for path in specs_root.rglob('spec.md'):
        try:
            rel = path.relative_to(specs_root)
        except ValueError:
            continue
        if len(rel.parts) >= 2:
            capabilities.add(rel.parts[0])
    return capabilities


def _validate_capability_metadata(*, title: str, capability: str, metadata: str) -> List[str]:
    """Validate structured metadata for one proposal capability bullet."""
    errors: List[str] = []
    metadata_text = str(metadata or '').strip()
    if not metadata_text:
        errors.append(f'capability `{capability}` missing required metadata after colon')
        return errors
    if title == 'New Capabilities':
        if PRIMARY_INVARIANT_RE.search(metadata_text) is None:
            errors.append(f'new capability `{capability}` missing `primary invariant=` metadata')
        if REASON_RE.search(metadata_text) is None:
            errors.append(f'new capability `{capability}` missing `reason=` metadata')
    if title == 'Modified Capabilities':
        if CHANGE_RE.search(metadata_text) is None:
            errors.append(f'modified capability `{capability}` missing `change=` metadata')
        if VIA_RE.search(metadata_text) is not None:
            errors.append(
                f'modified capability `{capability}` uses legacy `via=` metadata; '
                'route active changes directly by live capability name'
            )
    return errors


def _proposal_capabilities(
    folder: Path,
) -> Tuple[Set[str], Set[str], Dict[str, List[ProposalCapabilityEntry]], List[str]]:
    """Return proposal capability sets, entries, and parse errors."""
    proposal_path = folder / 'proposal.md'
    if not proposal_path.is_file():
        return set(), set(), {'New Capabilities': [], 'Modified Capabilities': []}, []

    text = read_text(proposal_path, encoding='utf-8-sig', errors='replace')
    sections = {'New Capabilities': set(), 'Modified Capabilities': set()}
    entries: Dict[str, List[ProposalCapabilityEntry]] = {
        'New Capabilities': [],
        'Modified Capabilities': [],
    }
    errors: List[str] = []
    parsed_sections, seen_titles, parse_errors = parse_proposal_capability_sections(text)
    try:
        axes = load_dynamic_facet_axes()
    except (TypeError, ValueError) as exc:
        return (
            set(),
            set(),
            entries,
            [f'proposal.md dynamic facet policy invalid: {exc}'],
        )

    for issue in parse_errors:
        errors.append(f'proposal.md {issue}')
    for title, parsed_entries in parsed_sections.items():
        entries[title] = list(parsed_entries)
        sections[title] = {entry.capability for entry in parsed_entries}
        for entry in parsed_entries:
            for issue in _validate_capability_metadata(
                title=title,
                capability=entry.capability,
                metadata=entry.metadata,
            ):
                errors.append(issue)
            for issue in validate_dynamic_facet_mapping(entry.dynamic_facets, axes=axes):
                errors.append(
                    'capability `{0}` has invalid dynamic facet metadata: {1}'.format(
                        entry.capability,
                        issue,
                    )
                )

    for title in ('New Capabilities', 'Modified Capabilities'):
        if title not in seen_titles:
            errors.append(f'proposal.md missing {title} section')

    return sections['New Capabilities'], sections['Modified Capabilities'], entries, errors


def _check_proposal_capabilities(folder: Path) -> List[str]:
    """Check proposal capability declarations against delta folders and live specs."""
    rel = normalize_slash_path(str(folder))
    root = _infer_repo_root(folder)
    live_capabilities = _existing_capabilities(root)
    new_capabilities, modified_capabilities, _entries, proposal_errors = _proposal_capabilities(
        folder
    )
    errors = [f'{rel}: {issue}' for issue in proposal_errors]
    delta_capabilities = _delta_capabilities(folder)

    for capability in sorted(new_capabilities):
        if capability in live_capabilities:
            errors.append(f'{rel}: proposal marks existing capability `{capability}` as new')
    for capability in sorted(modified_capabilities):
        if capability not in live_capabilities:
            errors.append(f'{rel}: proposal marks unknown capability `{capability}` as modified')

    declared = new_capabilities | modified_capabilities
    for capability in sorted(delta_capabilities - declared):
        errors.append(f'{rel}: delta capability `{capability}` is not declared in proposal.md')
    for capability in sorted(declared - delta_capabilities):
        errors.append(
            f'{rel}: proposal capability `{capability}` has no matching delta spec folder'
        )

    if new_capabilities and not (folder / 'design.md').is_file():
        errors.append(
            f'{rel}: design.md is required when introducing new capabilities '
            f'({", ".join(sorted(new_capabilities))})'
        )

    return errors


def _has_delta_specs(folder: Path) -> bool:
    """Return whether the change folder contains at least one delta spec file."""
    return bool(_delta_capabilities(folder))


def _check_tasks_status(folder: Path) -> List[str]:
    """Check the active change task status block against checklist state."""
    tasks_path = folder / 'tasks.md'
    if not tasks_path.is_file():
        return []

    rel = normalize_slash_path(str(folder))
    text = read_text(tasks_path, encoding='utf-8-sig', errors='replace')
    checked = len(CHECKBOX_DONE_RE.findall(text))
    total = len(CHECKBOX_TOTAL_RE.findall(text))
    errors: List[str] = []

    if total == 0:
        errors.append(f'{rel}: tasks.md contains no checklist items')

    progress_match = PROGRESS_RE.search(text)
    if progress_match is None:
        errors.append(f'{rel}: tasks.md missing Progress status line')
    else:
        progress_done = int(progress_match.group('done'))
        progress_total = int(progress_match.group('total'))
        if progress_done != checked or progress_total != total:
            errors.append(
                f'{rel}: tasks.md progress {progress_done}/{progress_total} '
                f'does not match checklist {checked}/{total}'
            )

    state_match = STATE_RE.search(text)
    if state_match is None:
        errors.append(f'{rel}: tasks.md missing State status line')
    elif state_match.group('state').strip().lower() == 'archived':
        errors.append(f'{rel}: active change tasks.md must not declare archived state')

    if total > 0 and checked == total:
        errors.append(
            f'{rel}: all tasks are complete; archive the change with '
            f'`python -m scripts.maintenance.archive_openspec_change {folder.name} --yes` '
            '(wraps official `openspec archive`; add `--skip-specs` only when live specs are already synced or spec updates are not required)'
        )

    return errors


def _check_folder(folder: Path) -> Tuple[List[str], List[str]]:
    """Check a single change folder for required and advisory artifacts."""
    rel = normalize_slash_path(str(folder))
    errors: List[str] = []
    warnings: List[str] = []
    for artifact in REQUIRED_ARTIFACTS:
        if not (folder / artifact).exists():
            errors.append(f'{rel}: missing required {artifact}')
    if not _has_delta_specs(folder):
        errors.append(f'{rel}: missing required spec delta under specs/<capability>/spec.md')
    errors.extend(_check_proposal_capabilities(folder))
    if not (folder / 'design.md').exists() and not _proposal_capabilities(folder)[0]:
        warnings.append(f'{rel}: no design.md (advisory - required for cross-boundary changes)')
    errors.extend(_check_tasks_status(folder))
    return errors, warnings


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    folders = _active_change_folders(root)

    if not folders:
        emit_line('No active change folders found.')
        return 0

    all_errors: List[str] = []
    all_warnings: List[str] = []

    for folder in folders:
        errors, warnings = _check_folder(folder)
        all_errors.extend(errors)
        all_warnings.extend(warnings)

    for warning in all_warnings:
        emit_line(f'[WARN] {warning}')

    if all_errors:
        emit_line('')
        emit_line('OpenSpec change completeness check FAILED.')
        for error in all_errors:
            emit_line(f'  - {error}')
        emit_line('')
        emit_line(
            'Each active change folder must contain at least: '
            + ', '.join(REQUIRED_ARTIFACTS)
            + ', one delta spec under specs/<capability>/spec.md, a valid proposal capability contract, '
            'optional dynamic facet metadata that matches the tracked registry, and a synchronized tasks.md status block.'
        )
        return 1

    emit_line(f'All {len(folders)} active change folder(s) are complete.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

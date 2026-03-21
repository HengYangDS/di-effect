"""Require spec deltas when code changes."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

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

OPEN_SPEC_MARKDOWN_PREFIXES = ('openspec/changes/', 'openspec/specs/', 'openspec/decisions/')
OPEN_SPEC_CONTROL_NAMES = {'README.md', 'template.md'}
OPEN_SPEC_ALLOWED_SECOND_LEVEL = {'active', 'archive'}
OPEN_SPEC_FRONT_MATTER_KEYS = (
    'id',
    'status',
    'owner',
    'date',
    'summary',
    'links',
    'ssot_refs',
)
OPEN_SPEC_REQUIRED_SECTIONS = {
    'changes': (
        'Summary',
        'Why',
        'Impacted Modules',
        'Spec Delta',
        'Risks',
        'Validation',
        'Rollback',
        'Migration Notes',
        'Evidence',
    ),
    'specs': (
        'Summary',
        'Context',
        'Goals',
        'Non-Goals',
        'Scope',
        'Interfaces',
        'Data Contracts',
        'Alternatives',
        'Constraints',
        'Risks',
        'Acceptance Criteria',
        'Validation',
        'Rollout',
        'Open Questions',
    ),
    'decisions': (
        'Summary',
        'Context',
        'Decision',
        'Alternatives Considered',
        'Consequences',
        'Rollback Plan',
        'Evidence',
    ),
}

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


def _is_openspec_markdown(path: str) -> bool:
    """Return whether path is an OpenSpec markdown doc."""
    if not path.endswith('.md'):
        return False
    if not path.startswith(OPEN_SPEC_MARKDOWN_PREFIXES):
        return False
    parts = path.split('/')
    name = Path(path).name
    if name in OPEN_SPEC_CONTROL_NAMES:
        return False
    return len(parts) >= 4 and parts[2] in OPEN_SPEC_ALLOWED_SECOND_LEVEL


def _layout_issue(path: str) -> Optional[str]:
    """Return a layout issue when OpenSpec markdown is stored in an invalid location."""
    if not path.endswith('.md') or not path.startswith(OPEN_SPEC_MARKDOWN_PREFIXES):
        return None
    parts = path.split('/')
    if len(parts) == 3 and parts[2] in OPEN_SPEC_CONTROL_NAMES:
        return None
    if len(parts) >= 4 and parts[2] in OPEN_SPEC_ALLOWED_SECOND_LEVEL:
        return None
    kind = parts[1] if len(parts) > 1 else 'unknown'
    return (
        f'{path}: invalid OpenSpec location. Use `openspec/{kind}/active/` or '
        f'`openspec/{kind}/archive/`; only `README.md` and `template.md` are allowed '
        f'under `openspec/{kind}/`.'
    )


def _doc_kind(path: str) -> str:
    """Map normalized path to OpenSpec kind."""
    if path.startswith('openspec/changes/'):
        return 'changes'
    if path.startswith('openspec/specs/'):
        return 'specs'
    return 'decisions'


def _extract_front_matter_keys(text: str) -> Optional[List[str]]:
    """Extract top-level front-matter keys when present."""
    source = text.lstrip('\ufeff')
    lines = source.splitlines()
    if not lines or lines[0].strip() != '---':
        return None

    keys: List[str] = []
    for line in lines[1:]:
        if line.strip() == '---':
            return keys
        if line.startswith((' ', '\t')):
            continue
        match = re.match(r'^([A-Za-z_][A-Za-z0-9_-]*):\s*', line)
        if match:
            keys.append(match.group(1))
    return None


def _extract_h2_headings(text: str) -> List[str]:
    """Extract all H2 headings."""
    return re.findall(r'^##\s+(.+?)\s*$', text, flags=re.MULTILINE)


def _missing_items(found: Sequence[str], required: Sequence[str]) -> List[str]:
    """Return missing items preserving required order."""
    found_set = set(found)
    return [item for item in required if item not in found_set]


def _validate_openspec_doc(path: str, text: str) -> List[str]:
    """Validate OpenSpec document against required metadata and sections."""
    kind = _doc_kind(path)
    headings = _extract_h2_headings(text)
    front_matter_keys = _extract_front_matter_keys(text)
    if front_matter_keys is None:
        return [f'{path}: missing front matter metadata block.']

    missing_meta = _missing_items(front_matter_keys, OPEN_SPEC_FRONT_MATTER_KEYS)
    missing_sections = _missing_items(headings, OPEN_SPEC_REQUIRED_SECTIONS[kind])

    issues: List[str] = []
    if missing_meta:
        issues.append(f'{path}: missing front-matter keys: {", ".join(missing_meta)}')
    if missing_sections:
        issues.append(f'{path}: missing required sections: {", ".join(missing_sections)}')
    return issues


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
        open_spec_markdown_paths = [
            path
            for path in normalized
            if path.endswith('.md') and path.startswith(OPEN_SPEC_MARKDOWN_PREFIXES)
        ]
        layout_issues: List[str] = []
        for path in open_spec_markdown_paths:
            issue = _layout_issue(path)
            if issue is not None:
                layout_issues.append(issue)
        if layout_issues:
            emit_line('OpenSpec layout validation failed.')
            for issue in layout_issues:
                emit_line(f'- {issue}')
            return 1

        open_spec_docs = [path for path in open_spec_markdown_paths if _is_openspec_markdown(path)]
        issues: List[str] = []
        for rel_path in open_spec_docs:
            abs_path = root / rel_path
            if not abs_path.exists():
                continue
            text = abs_path.read_text(encoding='utf-8')
            issues.extend(_validate_openspec_doc(rel_path, text))
        if issues:
            emit_line('OpenSpec metadata/section validation failed.')
            for issue in issues:
                emit_line(f'- {issue}')
            return 1
        emit_line('Spec delta detected.')
        return 0

    emit_line('Spec delta required for code changes.')
    emit_line(
        'Add a file under openspec/specs/active/, openspec/changes/active/, or openspec/decisions/active/.'
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())

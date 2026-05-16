"""Design-prep extraction ledger.

Responsibility: classify retained design-prep worktree paths for future absorption planning.
Usage: import from task-branch CLI surfaces and coordination reports.
Boundary: read-only path classification only; no worktree, branch, or file mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import decode_external_text

# ============================================================================
# Types and Constants
# ============================================================================

_DESIGN_PREP_BRANCH = 'task/kernel-convergence-design-prep'
_CLASSIFICATION_RULES_VERSION = 'di-effect.design-prep-extraction-ledger.v1'
_TEXT_SAMPLE_BYTES = 65536
_MIN_STATUS_ROW_LENGTH = 4
_POST_LTS_TOKENS = (
    'p312',
    'python 3.12',
    'python-312',
    'py312',
    '3.12+',
    'seatunnel',
    'openmetadata',
    'dagger',
    'pants',
)
_DESIGN_TOP_LEVELS = (
    'docs',
    'openspec',
    'rules',
    'skills',
    'tools',
    'examples',
    '.config',
    '.aiassistant',
)
_CODE_TOP_LEVELS = (
    'packages',
    'scripts',
    'tests',
)
_CODE_EXTENSIONS = (
    'py',
    'toml',
    'json',
    'yaml',
    'yml',
    'ini',
    'cfg',
)
_OPENSPEC_TOP_LEVELS = (
    '.config',
    'openspec',
    'packages',
    'rules',
    'scripts',
    'skills',
    'tests',
)

# ============================================================================
# Public API
# ============================================================================


def build_design_prep_extraction_ledger(
    primary_root: Path,
    *,
    design_prep_root: Optional[Path] = None,
    max_entries: Optional[int] = None,
) -> Mapping[str, object]:
    """Build a read-only extraction ledger for the retained design-prep worktree."""
    resolved_primary = Path(primary_root).resolve()
    resolved_design = (
        Path(design_prep_root).resolve()
        if design_prep_root is not None
        else _find_design_prep_root(resolved_primary)
    )
    if resolved_design is None or not resolved_design.is_dir():
        return _empty_ledger(resolved_primary, resolved_design)

    status_rows = _status_rows(resolved_design)
    entries = [
        _classify_status_entry(resolved_primary, resolved_design, row) for row in status_rows
    ]
    entries = [entry for entry in entries if entry]
    sorted_entries = sorted(entries, key=lambda item: str(item.get('path') or ''))
    limit = _entry_limit(max_entries)
    visible_entries = sorted_entries if limit is None else sorted_entries[:limit]
    return {
        'schema_version': _CLASSIFICATION_RULES_VERSION,
        'primary_root': resolved_primary.as_posix(),
        'design_prep_root': resolved_design.as_posix(),
        'design_prep_branch': _DESIGN_PREP_BRANCH,
        'present': True,
        'entry_count': len(sorted_entries),
        'visible_entry_count': len(visible_entries),
        'omitted_entry_count': max(0, len(sorted_entries) - len(visible_entries)),
        'summary': _summary(sorted_entries),
        'entries': visible_entries,
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _empty_ledger(primary_root: Path, design_prep_root: Optional[Path]) -> Mapping[str, object]:
    return {
        'schema_version': _CLASSIFICATION_RULES_VERSION,
        'primary_root': primary_root.as_posix(),
        'design_prep_root': design_prep_root.as_posix() if design_prep_root else '',
        'design_prep_branch': _DESIGN_PREP_BRANCH,
        'present': False,
        'entry_count': 0,
        'visible_entry_count': 0,
        'omitted_entry_count': 0,
        'summary': _summary(()),
        'entries': (),
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
        },
    }


def _find_design_prep_root(primary_root: Path) -> Optional[Path]:
    rows = _parse_worktree_porcelain(
        _git_command(primary_root, ('worktree', 'list', '--porcelain'))
    )
    for row in rows:
        if row.get('branch') == _DESIGN_PREP_BRANCH and row.get('path'):
            return Path(str(row['path'])).resolve()
    return None


def _status_rows(root: Path) -> Tuple[str, ...]:
    output = _git_command(root, ('status', '--short'))
    return tuple(line for line in output.splitlines() if line.strip())


def _classify_status_entry(
    primary_root: Path,
    design_root: Path,
    row: str,
) -> Mapping[str, object]:
    status, path_text = _parse_status_row(row)
    if not path_text:
        return {}
    primary_path = primary_root / path_text
    design_path = design_root / path_text
    status_kind = _status_kind(status)
    classification = _classification(primary_path, design_path, path_text, status_kind)
    return {
        'path': path_text,
        'status': status,
        'status_kind': status_kind,
        'classification': classification,
        'top_level': _top_level(path_text),
        'extension': _extension(path_text),
        'same_as_dev': _same_state(primary_path, design_path),
        'requires_openspec': _requires_openspec(path_text, classification),
    }


def _classification(
    primary_path: Path,
    design_path: Path,
    path_text: str,
    status_kind: str,
) -> str:
    if _same_state(primary_path, design_path):
        return 'absorbed_in_dev'
    if status_kind == 'deleted':
        return 'obsolete_or_rejected'
    sample = _text_sample(design_path)
    if _contains_any_token('{}\n{}'.format(path_text, sample), _POST_LTS_TOKENS):
        return 'post_lts_deferred'
    if _top_level(path_text) in _DESIGN_TOP_LEVELS:
        return 'useful_design_fact'
    if _top_level(path_text) in _CODE_TOP_LEVELS or _extension(path_text) in _CODE_EXTENSIONS:
        return 'py36_compatible_candidate'
    return 'requires_review'


def _summary(entries: Sequence[Mapping[str, object]]) -> Mapping[str, object]:
    return {
        'classification_counts': _counts(str(item.get('classification') or '') for item in entries),
        'status_kind_counts': _counts(str(item.get('status_kind') or '') for item in entries),
        'top_level_counts': _counts(str(item.get('top_level') or '') for item in entries),
        'extension_counts': _counts(str(item.get('extension') or '') for item in entries),
        'requires_openspec_count': sum(
            1 for item in entries if bool(item.get('requires_openspec'))
        ),
    }


def _parse_status_row(row: str) -> Tuple[str, str]:
    text = str(row or '').rstrip()
    if len(text) < _MIN_STATUS_ROW_LENGTH:
        return text.strip(), ''
    status = text[:2]
    path_text = text[3:].strip()
    if ' -> ' in path_text:
        path_text = path_text.split(' -> ', 1)[1].strip()
    return status, path_text.strip('"')


def _status_kind(status: str) -> str:
    if status == '??':
        return 'untracked'
    if 'D' in status:
        return 'deleted'
    if 'A' in status:
        return 'added'
    if 'M' in status:
        return 'modified'
    if 'R' in status:
        return 'renamed'
    return 'other'


def _same_state(primary_path: Path, design_path: Path) -> bool:
    primary_exists = primary_path.exists()
    design_exists = design_path.exists()
    if not primary_exists and not design_exists:
        return True
    if primary_exists != design_exists:
        return False
    if primary_path.is_file() and design_path.is_file():
        return _same_file_bytes(primary_path, design_path)
    return False


def _same_file_bytes(left: Path, right: Path) -> bool:
    try:
        if left.stat().st_size != right.stat().st_size:
            return False
        return left.read_bytes() == right.read_bytes()
    except OSError:
        return False


def _text_sample(path: Path) -> str:
    if not path.is_file():
        return ''
    try:
        with path.open('rb') as handle:
            return handle.read(_TEXT_SAMPLE_BYTES).decode('utf-8', errors='ignore')
    except OSError:
        return ''


def _contains_any_token(text: str, tokens: Sequence[str]) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in tokens)


def _requires_openspec(path_text: str, classification: str) -> bool:
    if classification == 'absorbed_in_dev':
        return False
    return _top_level(path_text) in _OPENSPEC_TOP_LEVELS


def _top_level(path_text: str) -> str:
    return str(path_text or '').split('/', 1)[0]


def _extension(path_text: str) -> str:
    basename = os.path.basename(str(path_text or ''))
    if '.' not in basename:
        return ''
    return basename.rsplit('.', 1)[1].lower()


def _entry_limit(value: Optional[int]) -> Optional[int]:
    if value is None:
        return None
    parsed = int(value)
    if parsed < 0:
        return None
    return parsed


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: Dict[str, int] = {}
    for value in values:
        key = value or 'unknown'
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _parse_worktree_porcelain(output: str) -> Tuple[Mapping[str, str], ...]:
    rows: List[Dict[str, str]] = []
    current: Dict[str, str] = {}
    for raw_line in str(output or '').splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                rows.append(current)
                current = {}
            continue
        if line.startswith('worktree '):
            if current:
                rows.append(current)
            current = {'path': line[len('worktree ') :].strip()}
        elif line.startswith('branch '):
            current['branch'] = _short_branch(line[len('branch ') :].strip())
    if current:
        rows.append(current)
    return tuple(rows)


def _short_branch(value: str) -> str:
    prefix = 'refs/heads/'
    return value[len(prefix) :] if value.startswith(prefix) else value


def _git_command(root: Path, args: Sequence[str]) -> str:
    command = ['git', '-C', root.as_posix()]
    command.extend(args)
    try:
        process = subprocess.Popen(  # noqa: S603
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        stdout, _stderr = process.communicate(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ''
    if command_exit_code(process) != 0:
        return ''
    return decode_external_text(stdout)

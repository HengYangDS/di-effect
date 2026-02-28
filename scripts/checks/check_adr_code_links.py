"""Validate ADR-to-code and code-to-ADR bidirectional links."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_cli.output import emit_line
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ADR_ID_RE = re.compile(r'ADR-\d{3}')
_SEPARATOR_ROW_RE = re.compile(r'^\|\s*[-:]+(?:\s*\|\s*[-:]+)+\s*\|?$')
_MIN_COLUMNS = 2

REGISTRY_REL = Path('docs/ssot/adr/ADR_CODE_LINKS.md')
ADR_ROOT_REL = Path('docs/ssot/adr')

_SECTION_ADR_TO_CODE = 'adr_to_code'
_SECTION_CODE_TO_ADR = 'code_to_adr'
_HEADER_LABELS = {'adr', 'code path'}

# ============================================================================
# Helpers
# ============================================================================


def _normalize_rel_path(raw: str) -> str:
    value = raw.strip().strip('`').replace('\\', '/').strip()
    if value.startswith('./'):
        value = value[2:]
    return value.rstrip('/')


def _split_entries(raw: str) -> List[str]:
    normalized = raw.replace('<br>', ',').replace(';', ',')
    parts = [_normalize_rel_path(part) for part in normalized.split(',')]
    return [part for part in parts if part]


def _extract_adr_ids(raw: str) -> List[str]:
    return sorted(set(ADR_ID_RE.findall(raw)))


def _is_table_row(line: str) -> bool:
    return line.strip().startswith('|')


def _is_separator_row(line: str) -> bool:
    return bool(_SEPARATOR_ROW_RE.match(line.strip()))


def _parse_section_marker(stripped: str) -> Optional[str]:
    lowered = stripped.lower()
    if lowered == '## adr to code mapping':
        return _SECTION_ADR_TO_CODE
    if lowered == '## code to adr mapping':
        return _SECTION_CODE_TO_ADR
    if stripped.startswith('## '):
        return ''
    return None


def _parse_table_row(stripped: str) -> Optional[Tuple[str, str]]:
    if not _is_table_row(stripped) or _is_separator_row(stripped):
        return None
    columns = [part.strip() for part in stripped.strip('|').split('|')]
    if len(columns) < _MIN_COLUMNS:
        return None
    return columns[0], columns[1]


def _is_header_cell(value: str) -> bool:
    return value.lower() in _HEADER_LABELS


def _apply_adr_to_code(
    left: str,
    right: str,
    idx: int,
    adr_to_code: Dict[str, Set[str]],
    errors: List[str],
) -> None:
    adr_ids = _extract_adr_ids(left)
    if len(adr_ids) != 1:
        errors.append('line {0}: invalid ADR cell: {1}'.format(idx, left))
        return
    adr_id = adr_ids[0]
    paths = set(_split_entries(right))
    if not paths:
        errors.append('line {0}: ADR {1} has no code paths'.format(idx, adr_id))
        return
    adr_to_code.setdefault(adr_id, set()).update(paths)


def _apply_code_to_adr(
    left: str,
    right: str,
    idx: int,
    code_to_adr: Dict[str, Set[str]],
    errors: List[str],
) -> None:
    path = _normalize_rel_path(left)
    if not path:
        errors.append('line {0}: empty code path cell'.format(idx))
        return
    adr_ids = _extract_adr_ids(right)
    if not adr_ids:
        errors.append('line {0}: code path {1} has no ADR IDs'.format(idx, path))
        return
    code_to_adr.setdefault(path, set()).update(adr_ids)


def _parse_registry(
    text: str,
) -> Tuple[Dict[str, Set[str]], Dict[str, Set[str]], List[str]]:
    adr_to_code: Dict[str, Set[str]] = {}
    code_to_adr: Dict[str, Set[str]] = {}
    errors: List[str] = []
    section = ''

    for idx, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        new_section = _parse_section_marker(stripped)
        if new_section is not None:
            section = new_section
            continue
        if not section:
            continue

        row = _parse_table_row(stripped)
        if row is None:
            continue

        left, right = row
        if _is_header_cell(left):
            continue

        if section == _SECTION_ADR_TO_CODE:
            _apply_adr_to_code(left, right, idx, adr_to_code, errors)
        elif section == _SECTION_CODE_TO_ADR:
            _apply_code_to_adr(left, right, idx, code_to_adr, errors)

    if not adr_to_code:
        errors.append('missing or empty "ADR to Code Mapping" table')
    if not code_to_adr:
        errors.append('missing or empty "Code to ADR Mapping" table')
    return adr_to_code, code_to_adr, errors


def _adr_file_exists(adr_root: Path, adr_id: str) -> bool:
    return any(adr_root.glob('**/{0}-*.md'.format(adr_id)))


def _validate_forward_mappings(
    root: Path,
    adr_root: Path,
    adr_to_code: Dict[str, Set[str]],
    code_to_adr: Dict[str, Set[str]],
    errors: List[str],
) -> None:
    for adr_id, code_paths in sorted(adr_to_code.items()):
        if not _adr_file_exists(adr_root, adr_id):
            errors.append('ADR file not found for {0}'.format(adr_id))
        for code_path in sorted(code_paths):
            if not (root / code_path).exists():
                errors.append('code path not found: {0}'.format(code_path))
            reverse = code_to_adr.get(code_path, set())
            if adr_id not in reverse:
                errors.append('missing reverse mapping: {0} -> {1}'.format(code_path, adr_id))


def _validate_reverse_mappings(
    root: Path,
    adr_root: Path,
    adr_to_code: Dict[str, Set[str]],
    code_to_adr: Dict[str, Set[str]],
    errors: List[str],
) -> None:
    for code_path, adr_ids in sorted(code_to_adr.items()):
        if not (root / code_path).exists():
            errors.append('code path not found: {0}'.format(code_path))
        for adr_id in sorted(adr_ids):
            if not _adr_file_exists(adr_root, adr_id):
                errors.append('ADR file not found for {0}'.format(adr_id))
            forward = adr_to_code.get(adr_id, set())
            if code_path not in forward:
                errors.append('missing forward mapping: {0} -> {1}'.format(adr_id, code_path))


def _validate_registry(root: Path, registry: Path, adr_root: Path) -> List[str]:
    if not registry.exists():
        return [
            'ADR code link registry not found: {0}'.format(registry.relative_to(root).as_posix())
        ]

    text = registry.read_text(encoding='utf-8')
    adr_to_code, code_to_adr, errors = _parse_registry(text)

    _validate_forward_mappings(root, adr_root, adr_to_code, code_to_adr, errors)
    _validate_reverse_mappings(root, adr_root, adr_to_code, code_to_adr, errors)

    return errors


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    registry = root / REGISTRY_REL
    adr_root = root / ADR_ROOT_REL

    errors = _validate_registry(root, registry, adr_root)
    if errors:
        emit_line('ADR code link validation errors:')
        for error in errors:
            emit_line('- {0}'.format(error))
        return 1

    emit_line('ADR code link check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Validate ADR-to-code and code-to-ADR bidirectional links."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ADR_ID_RE = re.compile(r'ADR-\d{3}')
_SEPARATOR_ROW_RE = re.compile(r'^\|\s*[-:]+(?:\s*\|\s*[-:]+)+\s*\|?$')
_MARKDOWN_LINK_RE = re.compile(r'^\[(?P<label>.+?)\]\((?P<target>[^)]+)\)$')
_MIN_COLUMNS = 2

REGISTRY_REL = Path('docs/adr/adr-code-links.md')
ADR_ROOT_REL = Path('docs/adr')

_SECTION_ADR_TO_CODE = 'adr_to_code'
_SECTION_CODE_TO_ADR = 'code_to_adr'
_HEADER_LABELS = {'adr', 'code path'}

# ============================================================================
# Helpers
# ============================================================================


def _resolve_link_target(raw: str, *, doc_rel: Optional[Path]) -> str:
    """Resolve one registry cell token into a repo-relative path string."""
    value = raw.strip()
    match = _MARKDOWN_LINK_RE.fullmatch(value)
    if match is not None:
        value = match.group('target').strip()
    value = value.strip('`').strip()
    if value.startswith('<') and value.endswith('>'):
        value = value[1:-1].strip()
    value = value.replace('\\', '/')
    if doc_rel is not None and value.startswith(('./', '../')):
        return os.path.normpath((doc_rel.parent / Path(value)).as_posix()).replace('\\', '/')
    return value


def _normalize_rel_path(raw: str, *, doc_rel: Optional[Path] = None) -> str:
    """Normalize a registry path cell into a relative path."""
    value = _resolve_link_target(raw, doc_rel=doc_rel)
    if value.startswith('./'):
        value = value[2:]
    return value.rstrip('/')


def _split_entries(raw: str, *, doc_rel: Optional[Path] = None) -> List[str]:
    """Split a cell containing multiple paths into entries."""
    normalized = raw.replace('<br>', ',').replace(';', ',')
    parts = [_normalize_rel_path(part, doc_rel=doc_rel) for part in normalized.split(',')]
    return [part for part in parts if part]


def _extract_adr_ids(raw: str) -> List[str]:
    """Extract ADR IDs from a cell."""
    return sorted(set(ADR_ID_RE.findall(raw)))


def _is_table_row(line: str) -> bool:
    """Return True if the line looks like a markdown table row."""
    return line.strip().startswith('|')


def _is_separator_row(line: str) -> bool:
    """Return True if the row is a table separator."""
    return bool(_SEPARATOR_ROW_RE.match(line.strip()))


def _parse_section_marker(stripped: str) -> Optional[str]:
    """Parse section markers and return the active section key."""
    lowered = stripped.lower()
    if lowered == '## adr to code mapping':
        return _SECTION_ADR_TO_CODE
    if lowered == '## code to adr mapping':
        return _SECTION_CODE_TO_ADR
    if stripped.startswith('## '):
        return ''
    return None


def _parse_table_row(stripped: str) -> Optional[Tuple[str, str]]:
    """Parse a table row into its left and right cells."""
    if not _is_table_row(stripped) or _is_separator_row(stripped):
        return None
    columns = [part.strip() for part in stripped.strip('|').split('|')]
    if len(columns) < _MIN_COLUMNS:
        return None
    return columns[0], columns[1]


def _is_header_cell(value: str) -> bool:
    """Return True when the cell is a header label."""
    return value.lower() in _HEADER_LABELS


def _apply_adr_to_code(
    left: str,
    right: str,
    idx: int,
    adr_to_code: Dict[str, Set[str]],
    errors: List[str],
    *,
    doc_rel: Optional[Path],
) -> None:
    """Apply ADR-to-code mappings from a table row."""
    adr_ids = _extract_adr_ids(left)
    if len(adr_ids) != 1:
        errors.append('line {0}: invalid ADR cell: {1}'.format(idx, left))
        return
    adr_id = adr_ids[0]
    paths = set(_split_entries(right, doc_rel=doc_rel))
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
    *,
    doc_rel: Optional[Path],
) -> None:
    """Apply code-to-ADR mappings from a table row."""
    path = _normalize_rel_path(left, doc_rel=doc_rel)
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
    *,
    doc_rel: Optional[Path] = None,
) -> Tuple[Dict[str, Set[str]], Dict[str, Set[str]], List[str]]:
    """Parse the registry markdown and return mappings plus errors."""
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
            _apply_adr_to_code(left, right, idx, adr_to_code, errors, doc_rel=doc_rel)
        elif section == _SECTION_CODE_TO_ADR:
            _apply_code_to_adr(left, right, idx, code_to_adr, errors, doc_rel=doc_rel)

    if not adr_to_code:
        errors.append('missing or empty "ADR to Code Mapping" table')
    if not code_to_adr:
        errors.append('missing or empty "Code to ADR Mapping" table')
    return adr_to_code, code_to_adr, errors


def _adr_file_exists(adr_root: Path, adr_id: str) -> bool:
    """Return True when an ADR file exists for the given ID."""
    return any(adr_root.glob('**/{0}-*.md'.format(adr_id)))


def _validate_forward_mappings(
    root: Path,
    existing_ids: Set[str],
    adr_to_code: Dict[str, Set[str]],
    code_to_adr: Dict[str, Set[str]],
    exists_cache: Dict[str, bool],
    errors: List[str],
) -> None:
    """Validate ADR-to-code mappings and their reverse links."""
    for adr_id, code_paths in sorted(adr_to_code.items()):
        if adr_id not in existing_ids:
            errors.append('ADR file not found for {0}'.format(adr_id))
        for code_path in sorted(code_paths):
            exists = exists_cache.get(code_path)
            if exists is None:
                exists = (root / code_path).exists()
                exists_cache[code_path] = exists
            if not exists:
                errors.append('code path not found: {0}'.format(code_path))
            reverse = code_to_adr.get(code_path, set())
            if adr_id not in reverse:
                errors.append('missing reverse mapping: {0} -> {1}'.format(code_path, adr_id))


def _validate_reverse_mappings(
    root: Path,
    existing_ids: Set[str],
    adr_to_code: Dict[str, Set[str]],
    code_to_adr: Dict[str, Set[str]],
    exists_cache: Dict[str, bool],
    errors: List[str],
) -> None:
    """Validate code-to-ADR mappings and their reverse links."""
    for code_path, mapped_ids in sorted(code_to_adr.items()):
        exists = exists_cache.get(code_path)
        if exists is None:
            exists = (root / code_path).exists()
            exists_cache[code_path] = exists
        if not exists:
            errors.append('code path not found: {0}'.format(code_path))
        for adr_id in sorted(mapped_ids):
            if adr_id not in existing_ids:
                errors.append('ADR file not found for {0}'.format(adr_id))
            forward = adr_to_code.get(adr_id, set())
            if code_path not in forward:
                errors.append('missing forward mapping: {0} -> {1}'.format(adr_id, code_path))


def _validate_registry(root: Path, registry: Path, adr_root: Path) -> List[str]:
    """Validate the ADR code link registry and return errors."""
    if not registry.exists():
        return [
            'ADR code link registry not found: {0}'.format(registry.relative_to(root).as_posix())
        ]

    text = read_text(registry, encoding='utf-8')
    adr_to_code, code_to_adr, errors = _parse_registry(
        text,
        doc_rel=registry.relative_to(root),
    )
    existing_ids = _existing_adr_ids(adr_root)
    exists_cache: Dict[str, bool] = {}

    _validate_forward_mappings(
        root,
        existing_ids,
        adr_to_code,
        code_to_adr,
        exists_cache,
        errors,
    )
    _validate_reverse_mappings(
        root,
        existing_ids,
        adr_to_code,
        code_to_adr,
        exists_cache,
        errors,
    )

    return errors


def _existing_adr_ids(adr_root: Path) -> Set[str]:
    """Return ADR IDs discovered under the ADR root once per validation run."""
    ids: Set[str] = set()
    _lowercase_re = re.compile(r'adr-(\d{3})', re.IGNORECASE)
    for path in adr_root.glob('**/*.md'):
        for m in _lowercase_re.finditer(path.name):
            ids.add('ADR-{0}'.format(m.group(1)))
    return ids


def _scope_relevant(
    changed_paths: List[str],
    *,
    registry_rel: Path,
    adr_root_rel: Path,
    mapped_code_paths: Set[str],
) -> bool:
    """Return whether current changed scope can affect ADR/code link integrity."""
    if not changed_paths:
        return True
    registry_token = registry_rel.as_posix()
    adr_prefix = adr_root_rel.as_posix().rstrip('/') + '/'
    normalized_code_paths = {str(item or '').strip().rstrip('/') for item in mapped_code_paths}
    for raw in changed_paths:
        path = str(raw or '').strip().replace('\\', '/').lstrip('./')
        if not path:
            continue
        if path == registry_token or path.startswith(adr_prefix):
            return True
        for code_path in normalized_code_paths:
            if not code_path:
                continue
            if path == code_path or path.startswith(code_path + '/'):
                return True
    return False


def _changed_paths(root: Path) -> List[str]:
    """Return normalized changed paths from git scope resolver."""
    paths = git_changed_files(root, base=None, head=None)
    return [str(path or '').strip().replace('\\', '/').lstrip('./') for path in paths if path]


def _mapped_code_paths(root: Path, registry: Path) -> Set[str]:
    """Return mapped code paths from registry for scope relevance checks."""
    if not registry.exists():
        return set()
    text = read_text(registry, encoding='utf-8')
    adr_to_code, code_to_adr, errors = _parse_registry(
        text,
        doc_rel=registry.relative_to(root),
    )
    if errors:
        return set()
    paths = set(code_to_adr.keys())
    for values in adr_to_code.values():
        paths.update(values)
    return paths


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    registry = root / REGISTRY_REL
    adr_root = root / ADR_ROOT_REL
    changed_paths = _changed_paths(root)
    mapped_paths = _mapped_code_paths(root, registry)
    if mapped_paths and not _scope_relevant(
        changed_paths,
        registry_rel=REGISTRY_REL,
        adr_root_rel=ADR_ROOT_REL,
        mapped_code_paths=mapped_paths,
    ):
        emit_check_skip('ADR code links', reason='unaffected by current change scope')
        return 0

    errors = _validate_registry(root, registry, adr_root)
    if errors:
        emit_check_failure_report(
            'ADR code links',
            rows=[('Registry', REGISTRY_REL.as_posix())],
            issues=errors,
            hint='keep docs/adr/adr-code-links.md symmetric with ADR files and governed code paths',
        )
        return 1

    emit_check_success('ADR code links')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

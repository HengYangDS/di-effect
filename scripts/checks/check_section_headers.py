"""Enforce root config section-header spacing conventions."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT_CONFIG_TARGETS = (
    '.editorconfig',
    '.gitattributes',
    '.gitignore',
    '.gitlab-ci.yml',
    '.pre-commit-config.yaml',
    '.readthedocs.yml',
    'justfile',
    'pyproject.toml',
    'tox.ini',
)
SECTION_GOVERNANCE_CONFIG = Path('.config/tooling/automation/section-governance.toml')
ROOT_CRITICAL_PROFILE = 'root-critical'

_DIVIDER_RE = re.compile(r'^(?P<indent>\s*)(?P<prefix>[#;])\s*(?P<bars>[=-]{10,})\s*$')
_HEADER_RE = re.compile(
    r'^(?P<indent>\s*)(?P<prefix>[#;])(?P<space>\s*)(?P<title>.*?)(?P<trail>\s*)$'
)


class _Divider(NamedTuple):
    """Divider metadata."""

    indent: str
    prefix: str
    bars: str


# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Sequence[str]) -> Tuple[bool, List[str], int]:
    """Parse CLI arguments."""
    tokens = [token for token in argv if token]
    if any(token in {'-h', '--help'} for token in tokens):
        emit_line(
            'Usage: python -m scripts.checks.check_section_headers [--check|--fix] [PATH ...]'
        )
        emit_line('Validate/fix section-header spacing in root config files.')
        return False, [], 0

    fix = False
    paths: List[str] = []
    unsupported: List[str] = []
    for token in tokens:
        if token == '--fix':
            fix = True
            continue
        if token == '--check':
            fix = False
            continue
        if token.startswith('-'):
            unsupported.append(token)
            continue
        paths.append(token)

    if unsupported:
        emit_line(f'Unsupported option(s): {" ".join(sorted(set(unsupported)))}', file=sys.stderr)
        return False, [], 2
    return fix, paths, 0


def _default_targets(root: Path) -> List[Path]:
    """Return default root config targets."""
    target_names = _root_config_targets(root)
    targets: List[Path] = []
    for name in target_names:
        path = root / name
        if path.is_file():
            targets.append(path.resolve())
    return targets


def _resolve_targets(root: Path, raw_paths: Sequence[str]) -> List[Path]:
    """Resolve CLI targets."""
    if not raw_paths:
        return _default_targets(root)

    targets: List[Path] = []
    seen = set()
    for raw in raw_paths:
        path = Path(raw)
        if not path.is_absolute():
            path = root / path
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file() or resolved in seen:
            continue
        seen.add(resolved)
        targets.append(resolved)
    return sorted(targets)


def _root_config_targets(root: Path) -> Tuple[str, ...]:
    """Return configured root targets when section-governance config is present."""
    config_path = root / SECTION_GOVERNANCE_CONFIG
    if not config_path.is_file():
        return ROOT_CONFIG_TARGETS
    try:
        payload = tomllib.loads(read_text(config_path, encoding='utf-8-sig', errors='replace'))
    except Exception:  # noqa: BLE001 - fallback to builtin targets on parse failures
        return ROOT_CONFIG_TARGETS
    profiles = payload.get('profiles') if isinstance(payload, dict) else None
    if not isinstance(profiles, list):
        return ROOT_CONFIG_TARGETS
    for profile in profiles:
        if not isinstance(profile, dict):
            continue
        if str(profile.get('name') or '').strip() != ROOT_CRITICAL_PROFILE:
            continue
        files = profile.get('files')
        if not isinstance(files, list):
            return ROOT_CONFIG_TARGETS
        normalized: List[str] = []
        for item in files:
            if not isinstance(item, str):
                continue
            token = item.strip().replace('\\', '/')
            if not token:
                continue
            normalized.append(token)
        if normalized:
            return tuple(dict.fromkeys(normalized))
    return ROOT_CONFIG_TARGETS


def _parse_divider(line: str) -> Optional[_Divider]:
    """Parse divider line metadata."""
    match = _DIVIDER_RE.match(line)
    if match is None:
        return None
    return _Divider(
        indent=match.group('indent'),
        prefix=match.group('prefix'),
        bars=match.group('bars'),
    )


def _is_matching_closing_divider(line: str, opening: _Divider) -> bool:
    """Return whether a line closes a section started by opening divider."""
    closing = _parse_divider(line)
    if closing is None:
        return False
    if closing.indent != opening.indent:
        return False
    if closing.prefix != opening.prefix:
        return False
    return closing.bars[0] == opening.bars[0]


def _parse_header_for_opening(line: str, opening: _Divider) -> Optional[str]:
    """Return stripped header title when line matches opening divider style."""
    match = _HEADER_RE.match(line)
    if match is None:
        return None
    if match.group('indent') != opening.indent:
        return None
    if match.group('prefix') != opening.prefix:
        return None
    title = match.group('title')
    if not title:
        return None
    stripped = title.strip()
    if not stripped:
        return None
    if set(stripped).issubset({'=', '-'}):
        return None
    return stripped


def _normalized_header_line(opening: _Divider, title: str) -> str:
    """Render normalized header line for a section title."""
    return f'{opening.indent}{opening.prefix} {title}'


def _collect_issues(lines: Sequence[str]) -> List[str]:
    """Collect section-header and whitespace issues."""
    issues: List[str] = []

    for index, line in enumerate(lines):
        if line != line.rstrip(' \t'):
            issues.append(f'{index + 1}: trailing whitespace')

    for index in range(len(lines) - 3):
        opening = _parse_divider(lines[index])
        if opening is None:
            continue

        if (
            lines[index + 1].strip() == ''
            and _parse_header_for_opening(lines[index + 2], opening) is not None
            and _is_matching_closing_divider(lines[index + 3], opening)
        ):
            issues.append(
                f'{index + 2}: blank line between divider and section header is not allowed'
            )

        if (
            _parse_header_for_opening(lines[index + 1], opening) is not None
            and lines[index + 2].strip() == ''
            and _is_matching_closing_divider(lines[index + 3], opening)
        ):
            issues.append(
                f'{index + 3}: blank line between section header and divider is not allowed'
            )

        title = _parse_header_for_opening(lines[index + 1], opening)
        if title is None or not _is_matching_closing_divider(lines[index + 2], opening):
            continue

        normalized = _normalized_header_line(opening, title)
        if lines[index + 1] != normalized:
            issues.append(f'{index + 2}: section header text must use single-space comment prefix')

    return issues


def _normalize_lines(lines: Sequence[str]) -> List[str]:
    """Normalize section-header and whitespace layout."""
    normalized = [line.rstrip(' \t') for line in lines]
    index = 0
    while index < len(normalized) - 3:
        opening = _parse_divider(normalized[index])
        if opening is None:
            index += 1
            continue

        if (
            normalized[index + 1].strip() == ''
            and _parse_header_for_opening(normalized[index + 2], opening) is not None
            and _is_matching_closing_divider(normalized[index + 3], opening)
        ):
            del normalized[index + 1]
            continue

        if (
            _parse_header_for_opening(normalized[index + 1], opening) is not None
            and normalized[index + 2].strip() == ''
            and _is_matching_closing_divider(normalized[index + 3], opening)
        ):
            del normalized[index + 2]
            continue

        title = _parse_header_for_opening(normalized[index + 1], opening)
        if title is not None and _is_matching_closing_divider(normalized[index + 2], opening):
            normalized[index + 1] = _normalized_header_line(opening, title)

        index += 1

    return normalized


def _validate_file(path: Path, root: Path, fix: bool) -> Tuple[List[str], bool]:
    """Validate a single file and optionally fix it."""
    rel = path.relative_to(root).as_posix()
    try:
        content = read_text(path, encoding='utf-8-sig')
    except OSError as exc:
        return [f'{rel}: unable to read file ({exc})'], False

    lines = content.splitlines()
    issues = [f'{rel}:{issue}' for issue in _collect_issues(lines)]
    if not fix:
        return issues, False

    normalized = _normalize_lines(lines)
    if normalized == lines:
        return issues, False

    updated = '\n'.join(normalized) + '\n'
    try:
        write_text(path, updated, encoding='utf-8', newline='\n')
    except OSError as exc:
        return [*issues, f'{rel}: unable to write file ({exc})'], False
    return issues, True


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Run section-header convention checks."""
    root = repo_root()
    fix, raw_paths, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code

    targets = _resolve_targets(root, raw_paths)
    all_issues: List[str] = []
    updated_files: List[str] = []
    for path in targets:
        issues, updated = _validate_file(path, root, fix=fix)
        all_issues.extend(issues)
        if updated:
            updated_files.append(path.relative_to(root).as_posix())

    if fix:
        if updated_files:
            emit_line('Section header convention updated:')
            for rel in sorted(updated_files):
                emit_line(f'- {rel}')
        else:
            emit_line('Section header convention already satisfied.')
        return 0

    if all_issues:
        emit_line('Section header convention violations:')
        for issue in all_issues:
            emit_line(f'- {issue}')
        return 1

    emit_line('Section header convention check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

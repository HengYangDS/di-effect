"""Commit-msg hook entrypoint."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

import _hook.repo.loading as repo_loading
from _hook.repo.env import _read_hook_text_lines

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parents[2]

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_TYPES = (
    'feat',
    'fix',
    'docs',
    'style',
    'refactor',
    'perf',
    'test',
    'build',
    'ci',
    'chore',
    'revert',
)
_DEFAULT_SUBJECT_MAX = 72
_MIN_ARGS = 2
_SKIP_SUBJECT_PREFIXES = ('Merge ', 'Revert "', 'fixup! ', 'squash! ')

# ============================================================================
# Public API
# ============================================================================


def run_commit_msg_validation() -> int:
    """Validate the commit subject from the hook message file."""
    if len(sys.argv) < _MIN_ARGS:
        return 0
    message_path = Path(sys.argv[1])
    if not message_path.is_file():
        return 0
    subject = _first_subject(_read_hook_text_lines(message_path, encoding='utf-8'))
    if not subject or subject.startswith(_SKIP_SUBJECT_PREFIXES):
        return 0
    types, subject_max = _load_config(_REPO_ROOT)
    if subject_max and len(subject) > subject_max:
        sys.stderr.write(f'ERROR: Commit subject too long (max {subject_max}).\n')
        sys.stderr.write(f'Got: {subject}\n')
        return 1
    types_pattern = '|'.join(re.escape(item) for item in types)
    scope = r'(?:\([A-Za-z0-9][A-Za-z0-9._/-]*\))?'
    bang = r'!?'
    task = r'(?:[A-Za-z0-9][A-Za-z0-9_-]*\s+\|\s+)?'
    pattern = re.compile(rf'^(?:{types_pattern}){scope}{bang}:\s+{task}.+$')
    if not pattern.match(subject):
        sys.stderr.write('ERROR: Commit subject must follow Conventional Commits.\n')
        sys.stderr.write('Examples:\n')
        sys.stderr.write('  feat(scope): task_id | summary\n')
        sys.stderr.write('  fix: summary\n')
        sys.stderr.write(f'Allowed types: {", ".join(types)}\n')
        sys.stderr.write(f'Got: {subject}\n')
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _first_subject(lines: List[str]) -> str:
    """Return the first non-comment commit subject line."""
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        return stripped
    return ''


def _load_config(root: Path) -> Tuple[List[str], int]:
    """Load optional commit-message configuration from repo policy."""
    loader = repo_loading._import_repo_module(
        'di_effect_stdlib.config.loaders.formats.toml',
        root=root,
    )
    error_module = repo_loading._import_repo_module(
        'di_effect_core.exceptions.configuration.config',
        root=root,
    )
    config_error = error_module.ConfigError

    types = list(_DEFAULT_TYPES)
    subject_max = _DEFAULT_SUBJECT_MAX
    config_path = root / '.config' / 'tooling' / 'control_plane' / 'git.toml'
    if not config_path.is_file():
        return types, subject_max
    try:
        data = loader.load_toml_mapping(config_path)
    except (OSError, ValueError) as exc:
        if isinstance(exc, config_error):
            return types, subject_max
        return types, subject_max
    except Exception as exc:  # pragma: no cover - keeps hook resilient to optional loader stacks.
        if isinstance(exc, config_error):
            return types, subject_max
        raise
    raw_types = data.get('commit_types')
    if isinstance(raw_types, list):
        normalized = [str(item).strip().lower() for item in raw_types if str(item).strip()]
        if normalized:
            types = normalized
    raw_max = data.get('commit_subject_max')
    parsed_max = _parse_subject_max(raw_max)
    if parsed_max is not None:
        subject_max = parsed_max
    return types, subject_max


def _parse_subject_max(value: object) -> Optional[int]:
    """Return one integer subject limit, or `None` when the value is invalid."""
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

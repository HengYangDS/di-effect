#!/usr/bin/env python
"""Check format selection rules for conditional formats.

Exit codes:
  0: ok
  1: violations found
  2: usage error
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set
from typing import Tuple

from di_effect_cli.output import emit_line
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._git_utils import git_ls_files
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT_ALLOWED_FILES = {
    '.pre-commit-config.yaml',
    '.readthedocs.yml',
    'tox.ini',
}

YAML_PREFIXES = {'.config/', '.github/', 'rules/', 'tools/'}
XML_PREFIXES = {'.config/'}
INI_PREFIXES = {'.config/'}
TOOL_PREFIXES = {'.config/', '.github/', 'tools/'}

EXT_ALLOWLIST: Dict[str, Set[str]] = {
    '.yaml': YAML_PREFIXES,
    '.yml': YAML_PREFIXES,
    '.xml': XML_PREFIXES,
    '.ini': INI_PREFIXES,
    '.cfg': INI_PREFIXES,
    '.json5': TOOL_PREFIXES,
    '.jsonc': TOOL_PREFIXES,
    '.hcl': TOOL_PREFIXES,
    '.cue': TOOL_PREFIXES,
    '.dhall': TOOL_PREFIXES,
    '.jsonnet': TOOL_PREFIXES,
    '.nickel': TOOL_PREFIXES,
    '.star': TOOL_PREFIXES,
    '.proto': TOOL_PREFIXES,
    '.avsc': TOOL_PREFIXES,
    '.avdl': TOOL_PREFIXES,
    '.fbs': TOOL_PREFIXES,
    '.capnp': TOOL_PREFIXES,
}

# ============================================================================
# Helpers
# ============================================================================


def _iter_candidates(root: Path) -> Iterable[Path]:
    suffixes = tuple(EXT_ALLOWLIST)
    pathspecs = [f'*{suffix}' for suffix in suffixes]
    return git_ls_files(root, pathspecs, include_untracked=True, suffixes=suffixes) or []


def _is_allowed(rel: str, ext: str) -> bool:
    if rel in ROOT_ALLOWED_FILES:
        return True
    prefixes = EXT_ALLOWLIST.get(ext)
    if not prefixes:
        return True
    return any(rel.startswith(prefix) for prefix in prefixes)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    violations: List[Tuple[str, str]] = []
    for path in _iter_candidates(root):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        ext = path.suffix.lower()
        if ext not in EXT_ALLOWLIST:
            continue
        if not _is_allowed(rel, ext):
            violations.append((rel, ext))

    if not violations:
        emit_line('Format selection check passed.')
        return 0

    emit_line('Format selection violations (use TOML/JSON or tool-bound locations):')
    for rel, ext in sorted(violations):
        emit_line(f'- {rel} ({ext})')
    emit_line('')
    emit_line('Allowed prefixes by extension:')
    for ext, prefixes in sorted(EXT_ALLOWLIST.items()):
        prefix_list = ', '.join(sorted(prefixes)) if prefixes else '(none)'
        emit_line(f'- {ext}: {prefix_list}')
    emit_line('')
    emit_line('Allowed root files:')
    for name in sorted(ROOT_ALLOWED_FILES):
        emit_line(f'- {name}')
    emit_line('')
    emit_line('See docs/ssot/guides/reference/13_FORMAT_SELECTION_GUIDE.md for policy.')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())

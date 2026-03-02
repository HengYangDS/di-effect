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
from typing import List
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.format.checks import collect_extension_violations
from di_effect_tooling.format.checks import collect_json_allowlist_violations
from di_effect_tooling.format.checks import collect_json_violations
from di_effect_tooling.format.policy import EXT_ALLOWLIST
from di_effect_tooling.format.policy import ROOT_ALLOWED_FILES
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _emit_allowed_prefixes() -> None:
    """Emit allowed prefixes."""
    for ext, prefixes in sorted(EXT_ALLOWLIST.items()):
        prefix_list = ', '.join(sorted(prefixes)) if prefixes else '(none)'
        emit_line(f'- {ext}: {prefix_list}')


def _emit_allowed_root_files() -> None:
    """Emit allowed root files."""
    for name in sorted(ROOT_ALLOWED_FILES):
        emit_line(f'- {name}')


def _emit_violations(
    violations: List[Tuple[str, str]],
    json_violations: List[Tuple[str, str]],
    json_allowlist_violations: List[str],
) -> int:
    """Emit violations."""
    if not violations and not json_violations and not json_allowlist_violations:
        emit_line('Format selection check passed.')
        return 0

    emit_line('Format selection violations (use TOML/JSON or tool-bound locations):')
    for rel, ext in sorted(violations):
        emit_line(f'- {rel} ({ext})')
    if json_violations:
        emit_line('')
        emit_line('JSON format violations (migrate to TOML):')
        for rel, reason in sorted(json_violations):
            emit_line(f'- {rel}: {reason}')
    if json_allowlist_violations:
        emit_line('')
        emit_line('JSON allowlist violations (move to TOML/YAML or approved location):')
        for rel in sorted(json_allowlist_violations):
            emit_line(f'- {rel}')
    emit_line('')
    emit_line('Allowed prefixes by extension:')
    _emit_allowed_prefixes()
    emit_line('')
    emit_line('Allowed root files:')
    _emit_allowed_root_files()
    emit_line('')
    emit_line('See docs/ssot/guides/reference/13_FORMAT_SELECTION_GUIDE.md for policy.')
    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    violations = collect_extension_violations(root)
    json_violations = collect_json_violations(root)
    json_allowlist_violations = collect_json_allowlist_violations(root)
    return _emit_violations(violations, json_violations, json_allowlist_violations)


if __name__ == '__main__':
    raise SystemExit(main())

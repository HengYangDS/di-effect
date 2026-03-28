"""Fail if tests are not organized under component subdirectories."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Set

from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _check_layer(layer_root: Path, allowed_files: Set[str]) -> List[Path]:
    """Return check layer."""
    offenders: List[Path] = []
    if not layer_root.exists():
        return offenders
    for entry in sorted(layer_root.iterdir()):
        if entry.is_file():
            if entry.name in allowed_files:
                continue
            if entry.suffix == '.py':
                offenders.append(entry)
    return offenders


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    tests_root = root / 'tests'
    if not tests_root.exists():
        emit_check_skip('Test layout', reason='tests/ directory not found')
        return 0

    layers: Dict[str, Set[str]] = {
        'unit': {'__init__.py'},
        'integration': {'__init__.py'},
        'property': {'__init__.py'},
        'e2e': {'__init__.py'},
    }

    offenders: List[Path] = []
    for layer, allowed in layers.items():
        offenders.extend(_check_layer(tests_root / layer, allowed))

    if offenders:
        emit_line('Unexpected test files found at layer root:')
        for entry in offenders:
            emit_line(f'- {entry.relative_to(root)}')
        emit_line('Move tests under tests/<layer>/<component>/ or tests/e2e/<domain>/.')
        return 1

    emit_line('Test layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

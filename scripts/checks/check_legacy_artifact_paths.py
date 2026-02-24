"""Fail if legacy artifact paths appear in docs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.text.paths import iter_text_paths
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


LEGACY_MARKERS = (
    'var/artifacts/evidence',
    'var/e2e-artifacts',
    'var/airflow-artifacts',
)

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    docs_root = root / 'docs'
    if not docs_root.exists():
        emit_line('docs/ directory not found.')
        return 0

    offenders = []
    for path in iter_text_paths(root, [docs_root], suffixes=('.md',)):
        try:
            lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, 1):
            for marker in LEGACY_MARKERS:
                if marker in line:
                    rel = path.relative_to(root)
                    offenders.append(f"{rel}:{idx} contains legacy path '{marker}'")
                    break

    if offenders:
        emit_line('Legacy artifact paths detected:')
        for item in offenders:
            emit_line(f'- {item}')
        emit_line('Use var/evidence and var/artifacts/e2e/* instead.')
        return 1

    emit_line('Legacy artifact path check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Fail if legacy artifact paths appear in docs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text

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
        print('docs/ directory not found.')
        return 0

    offenders = []
    for path in sorted(docs_root.rglob('*.md')):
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
        print('Legacy artifact paths detected:')
        for item in offenders:
            print(f'- {item}')
        print('Use var/evidence and var/artifacts/e2e/* instead.')
        return 1

    print('Legacy artifact path check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

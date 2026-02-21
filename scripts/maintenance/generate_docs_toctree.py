"""Generate a complete docs toctree for linkcheck inputs."""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from pathlib import Path

# ============================================================================
# Config
# ============================================================================

ROOT = Path(__file__).resolve().parents[2]
DOCS_ROOT = ROOT / 'docs'
OUTPUT_PATH = DOCS_ROOT / '_generated' / 'all_docs.rst'

EXCLUDE_DIRS = {'_build', '_static', '_templates', '_generated'}
EXCLUDE_FILES = {Path('index.rst')}

# ============================================================================
# Helpers
# ============================================================================


def _iter_docs() -> list[str]:
    docnames: list[str] = []
    for path in DOCS_ROOT.rglob('*'):
        if path.suffix not in {'.md', '.rst'}:
            continue
        rel = path.relative_to(DOCS_ROOT)
        if rel in EXCLUDE_FILES:
            continue
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        docnames.append(rel.with_suffix('').as_posix())
    return sorted(set(docnames))


def _build_toctree(docnames: list[str]) -> str:
    lines = [
        'All Docs',
        '========',
        '',
        '.. toctree::',
        '   :maxdepth: 1',
        '',
    ]
    # all_docs.rst lives under docs/_generated, so we need to step back to docs/ root.
    lines.extend(f'   ../{name}' for name in docnames)
    lines.append('')
    return '\n'.join(lines)


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    docnames = _iter_docs()
    OUTPUT_PATH.write_text(_build_toctree(docnames), encoding='utf-8')
    print(f'Generated {OUTPUT_PATH} with {len(docnames)} entries')


if __name__ == '__main__':
    main()

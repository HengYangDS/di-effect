"""Generate a complete docs toctree for linkcheck inputs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import write_text

# ============================================================================
# Config
# ============================================================================

ROOT = repo_root()
DOCS_ROOT = ROOT / 'docs'
OUTPUT_PATH = DOCS_ROOT / '_generated' / 'all_docs.rst'

EXCLUDE_DIRS = {'_build', '_static', '_templates', '_generated'}
EXCLUDE_FILES = {Path('index.rst')}

# ============================================================================
# Helpers
# ============================================================================


def _iter_docs() -> List[str]:
    docnames: List[str] = []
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


def _build_toctree(docnames: List[str]) -> str:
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
    docnames = _iter_docs()
    write_text(
        OUTPUT_PATH,
        _build_toctree(docnames),
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )
    emit_line(f'Generated {OUTPUT_PATH} with {len(docnames)} entries')


if __name__ == '__main__':
    main()

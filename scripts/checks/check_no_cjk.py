"""Check SSOT docs for CJK characters."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import List

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ROOT = Path('docs/ssot')
CJK_RE = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]')

# ============================================================================
# Helpers
# ============================================================================


def _resolve_root() -> Path:
    if ROOT.is_absolute():
        return ROOT
    return (repo_root() / ROOT).resolve()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = _resolve_root()
    if not root.exists():
        emit_line('docs/ssot dir not found.', file=sys.stderr)
        return 2

    errors: List[str] = []

    for path in sorted(root.rglob('*.md')):
        text = read_text(path, encoding='utf-8-sig')
        for idx, line in enumerate(text.splitlines(), 1):
            if CJK_RE.search(line):
                errors.append(f'{path}:{idx} contains CJK characters')

    if errors:
        for err in errors:
            emit_line(f'- {err}')
        emit_line('\nCJK check: FAIL')
        return 1

    emit_line('CJK check: PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

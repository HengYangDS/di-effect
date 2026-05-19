"""Documentation metrics runtime."""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths

# ============================================================================
# Public API
# ============================================================================


def run_doc_metrics(paths: Sequence[Path] | None = None, *, json_output: bool = False) -> int:
    """Return the run doc metrics result."""
    selected = selected_markdown_paths(paths)
    payload = {'documents': len(selected), 'total_lines': _count_lines(selected)}
    if json_output:
        emit_line(json.dumps(payload, ensure_ascii=True, sort_keys=True))
    else:
        emit_line(f'Doc metrics: {payload["documents"]} documents, {payload["total_lines"]} lines')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _count_lines(paths: Sequence[Path]) -> int:
    total = 0
    for path in paths:
        try:
            total += len(read_lines(path, encoding='utf-8'))
        except OSError:
            continue
    return total

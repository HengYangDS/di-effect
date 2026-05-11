"""Documentation size check runtime."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SOFT_LINES = 900
DEFAULT_HARD_LINES = 1400

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    hard = DEFAULT_HARD_LINES
    findings = []
    for path in selected_markdown_paths(getattr(args, 'paths', None)):
        try:
            lines = len(read_lines(path, encoding='utf-8'))
        except OSError:
            continue
        if lines > hard:
            findings.append(f'{path}: {lines} lines exceeds hard limit {hard}')
    if getattr(args, 'warn_only', False):
        findings = []
    return emit_findings(
        'Doc size', findings, hint='split oversized documents along semantic boundaries'
    )

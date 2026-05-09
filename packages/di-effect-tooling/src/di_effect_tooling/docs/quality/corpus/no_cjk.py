"""Documentation language-boundary check runtime."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.quality.scan_runtime import count_cjk_lines
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    paths = selected_markdown_paths(getattr(args, 'paths', None))
    return emit_findings(
        'Docs CJK boundary',
        count_cjk_lines(paths),
        hint='translate or isolate non-English prose in explicitly governed translation surfaces',
    )

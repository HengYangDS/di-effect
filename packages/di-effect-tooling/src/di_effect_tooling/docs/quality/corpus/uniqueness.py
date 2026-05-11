"""Documentation corpus uniqueness check runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = Path('docs')
DEFAULT_THRESHOLD = 0.92
DEFAULT_MAX_PAIRS = 20

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    seen: Dict[str, Path] = {}
    findings: List[str] = []
    for path in selected_markdown_paths(
        getattr(args, 'paths', None), default_root=Path(str(getattr(args, 'root', DEFAULT_ROOT)))
    ):
        try:
            normalized = ' '.join(read_text(path, encoding='utf-8').split())
        except OSError:
            continue
        if not normalized:
            continue
        first = seen.get(normalized)
        if first is not None:
            findings.append(f'exact duplicate: {first} <-> {path}')
            if len(findings) >= int(getattr(args, 'max_pairs', DEFAULT_MAX_PAIRS)):
                break
        else:
            seen[normalized] = path
    if getattr(args, 'warn_only', False):
        findings = []
    return emit_findings(
        'Doc uniqueness', findings, hint='merge duplicate docs or tighten document scope'
    )

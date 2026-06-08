"""DocOS deprecated-document archive proposal generation."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Callable
from datetime import date
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.docos.reporting.markdown import render_markdown_table
from di_effect_tooling.docs.docos.runtime.clock import utc_today
from di_effect_tooling.docs.docos.runtime.history import resolve_last_modified_resolver
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

LastModifiedResolver = Callable[[str, Path], date | None]
_STATUS_RE = re.compile(
    r'^(?:status|-\s+\*\*Status\*\*):\s*deprecated\s*$', re.IGNORECASE | re.MULTILINE
)

# ============================================================================
# Public API
# ============================================================================


def generate_deprecated_proposals(
    *,
    catalog_path: Path,
    output_path: Path,
    root: Path,
    threshold_days: int = 180,
    today: date | None = None,
    last_modified_resolver: LastModifiedResolver | None = None,
) -> dict[str, object]:
    """Generate archive proposals for documents deprecated beyond the threshold."""
    current_day = today or utc_today()
    resolver = resolve_last_modified_resolver(last_modified_resolver)
    catalog = load_json_mapping(catalog_path, encoding='utf-8')
    entries = mapping_sequence(catalog.get('entries'))
    proposals = []
    for entry in entries:
        if not entry.get('exists', False):
            continue
        path = str(entry.get('path', ''))
        target = root / path
        if not target.is_file() or not _is_deprecated(target):
            continue
        modified = resolver(path, root)
        if modified is None:
            continue
        age_days = (current_day - modified).days
        if age_days >= threshold_days:
            proposals.append((path, modified.isoformat(), age_days))
    write_text_path(output_path, _render_proposals(proposals), encoding='utf-8')
    return {'proposal_count': len(proposals)}


# ============================================================================
# Private Helpers
# ============================================================================


def _is_deprecated(path: Path) -> bool:
    return _STATUS_RE.search(read_text(path, encoding='utf-8')) is not None


def _render_proposals(rows: list[tuple]) -> str:
    lines = ['# DocOS Archive Proposals', '']
    if not rows:
        lines.append('No archive proposals.\n')
        return '\n'.join(lines)
    lines.append(render_markdown_table(['Path', 'Deprecated Since', 'Age Days'], rows))
    return '\n'.join(lines)

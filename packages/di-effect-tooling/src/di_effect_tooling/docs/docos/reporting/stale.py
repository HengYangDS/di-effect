"""DocOS stale-document report generation."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_tooling.docs.docos.reporting.markdown import render_markdown_table
from di_effect_tooling.docs.docos.runtime.clock import utc_today
from di_effect_tooling.docs.docos.runtime.history import resolve_last_modified_resolver
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

LastModifiedResolver = Callable[[str, Path], Optional[date]]

# ============================================================================
# Public API
# ============================================================================


def generate_stale_report(
    *,
    catalog_path: Path,
    ownership_path: Path,
    output_path: Path,
    today: Optional[date] = None,
    last_modified_resolver: Optional[LastModifiedResolver] = None,
) -> Dict[str, object]:
    """Generate a stale-document report from catalog entries and ownership policy."""
    current_day = today or utc_today()
    resolver = resolve_last_modified_resolver(last_modified_resolver)
    catalog = load_json_mapping(catalog_path, encoding='utf-8')
    ownership = load_optional_toml_mapping(ownership_path)
    entries = mapping_sequence(catalog.get('entries'))
    stale_rows = []
    checked = 0
    root = (
        catalog_path.parent.parent if catalog_path.parent.name == '_meta' else catalog_path.parent
    )
    for entry in entries:
        if not entry.get('exists', False):
            continue
        path = str(entry.get('path', ''))
        zone = str(entry.get('zone', ''))
        modified = resolver(path, root)
        if modified is None:
            continue
        checked += 1
        owner, cadence = _ownership_for_zone(ownership, zone)
        age_days = (current_day - modified).days
        if age_days > cadence:
            stale_rows.append((path, owner, modified.isoformat(), age_days, cadence))
    content = _render_stale_report(stale_rows, checked)
    write_text_path(output_path, content, encoding='utf-8')
    return {'total_stale': len(stale_rows), 'total_checked': checked}


# ============================================================================
# Private Helpers
# ============================================================================


def _ownership_for_zone(ownership: Dict[str, object], zone: str) -> tuple:
    defaults = mapping_or_empty(ownership.get('defaults'))
    default_owner = 'unowned'
    default_cadence = 180
    if defaults:
        default_owner = str(defaults.get('owner', default_owner))
        default_cadence = int_value(defaults.get('review_cadence_days'), default=default_cadence)
    zone_data = mapping_or_empty(ownership.get('zone'))
    specific = mapping_or_empty(zone_data.get(zone))
    if specific:
        return (
            str(specific.get('owner', default_owner)),
            int_value(specific.get('review_cadence_days'), default=default_cadence),
        )
    return default_owner, default_cadence


def _render_stale_report(rows: List[tuple], checked: int) -> str:
    lines = ['# DocOS Stale Documents', '', f'Checked documents: {checked}', '']
    if not rows:
        lines.append('No stale documents found.\n')
        return '\n'.join(lines)
    lines.append(
        render_markdown_table(['Path', 'Owner', 'Last Modified', 'Age Days', 'Cadence'], rows)
    )
    return '\n'.join(lines)

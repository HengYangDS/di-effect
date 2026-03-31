"""Backward-compatible private aliases for IDE settings XML helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.sync.ide_settings_xml import find_component as _find_component
from scripts.sync.ide_settings_xml import parse_xml as _parse_xml
from scripts.sync.ide_settings_xml import remove_option as _remove_option
from scripts.sync.ide_settings_xml import serialize as _serialize
from scripts.sync.ide_settings_xml import set_option as _set_option

# ============================================================================
# Exports
# ============================================================================

__all__ = ['_find_component', '_parse_xml', '_remove_option', '_serialize', '_set_option']

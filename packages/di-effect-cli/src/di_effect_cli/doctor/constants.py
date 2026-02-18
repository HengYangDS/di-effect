"""Shared constants for the doctor CLI.

Responsibility: Define shared constants for the doctor CLI.
Usage: Import constants instead of duplicating literals.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EVIDENCE_DIR_ENV',
    'PLUGIN_GROUP',
    'PLUGIN_NAME_RE',
    'PLUGIN_SNAPSHOT_NAME',
    'RESERVED_COMMANDS',
    'TEMPLATE_FORMATS',
]

# ============================================================================
# Types and Constants
# ============================================================================

PLUGIN_GROUP = 'di_effect_cli.plugins'
EVIDENCE_DIR_ENV = 'DI_EFFECT_EVIDENCE_DIR'
PLUGIN_SNAPSHOT_NAME = 'cli_plugins.json'
RESERVED_COMMANDS = frozenset(['doctor', 'init'])
TEMPLATE_FORMATS = frozenset(['toml', 'json'])
PLUGIN_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]*$')

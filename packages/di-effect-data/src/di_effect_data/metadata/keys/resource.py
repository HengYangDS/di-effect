"""Resource-oriented metadata keys and resource-type value constants.

Responsibility: Define canonical resource metadata keys and resource-type values for data-platform flows.
Usage: Import when reading or writing resource locator and pack metadata.
Boundary: Constants only; no runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Types and Constants
# ============================================================================

RESOURCE_URI: Final[str] = 'resource.uri'
RESOURCE_TYPE: Final[str] = 'resource.type'
RESOURCE_PACK: Final[str] = 'resource.pack'
RESOURCE_CID: Final[str] = 'resource.cid'
RESOURCE_TYPE_DDB: Final[str] = 'ddb'
RESOURCE_TYPE_SQL: Final[str] = 'sql'

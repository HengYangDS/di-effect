"""Core constants shared across runtime and extensions.

Responsibility: Define shared constant values and defaults so defaults stay consistent.
Usage: Import constants instead of duplicating literals.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_ENCODING',
    'DEFAULT_MAX_COLLECTION_SIZE',
    'DEFAULT_MAX_RECURSION_DEPTH',
    'JSON_MAX_SIZE',
    'MAX_DELIMITER_LENGTH',
    'MAX_RESOLUTION_DEPTH',
    'MAX_DEPENDENCY_GRAPH_SIZE',
    'DEFAULT_RESOLUTION_TIMEOUT_MS',
    'MAX_FACTORY_EXECUTION_TIME_MS',
    'MAX_SINGLETON_CACHE_SIZE',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ENCODING: Final[str] = 'utf-8'

DEFAULT_MAX_COLLECTION_SIZE: Final[int] = 100
DEFAULT_MAX_RECURSION_DEPTH: Final[int] = 10

JSON_MAX_SIZE: Final[int] = 10_000_000
MAX_DELIMITER_LENGTH: Final[int] = 10

# Resource Limits

# Maximum dependency resolution depth to prevent stack overflow.
# Deeply nested graphs (>100 levels) indicate design issues and risk recursion limits.
MAX_RESOLUTION_DEPTH: Final[int] = 100

# Maximum number of dependencies in a single graph.
# Graphs with >10,000 nodes indicate unbounded growth and can exhaust memory.
# Consider partitioning large dependency graphs.
MAX_DEPENDENCY_GRAPH_SIZE: Final[int] = 10_000

# Default timeout for dependency resolution (milliseconds).
# Guidance for higher-level wrappers; core does not enforce timeouts.
# Tune based on observed P99 latency with safety margin.
DEFAULT_RESOLUTION_TIMEOUT_MS: Final[int] = 30_000  # 30 seconds

# Maximum factory execution time (milliseconds).
# Guidance for wrappers; core does not enforce factory timeouts.
# Factory functions should complete quickly (<1s typical).
MAX_FACTORY_EXECUTION_TIME_MS: Final[int] = 5_000  # 5 seconds

# Maximum singleton cache size (number of instances).
# Unbounded caches cause memory exhaustion. Use LRU eviction or external caching for larger sets.
MAX_SINGLETON_CACHE_SIZE: Final[int] = 10_000

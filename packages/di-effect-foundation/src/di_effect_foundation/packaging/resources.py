"""Resource loading helpers.

Responsibility: Provide stdlib package resource access for packaged data loading.
Usage: Use when reading package data files.
Boundary: No external storage or IO policy.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.resources as resources

# ============================================================================
# Public API
# ============================================================================

files = resources.files

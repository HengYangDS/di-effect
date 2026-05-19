"""TOML loading helpers.

Responsibility: Provide a stable TOML parser binding for config parsing.
Usage: Use when parsing TOML content from files or strings.
Boundary: No file IO or config policy.
"""

# ============================================================================
# Imports
# ============================================================================

import tomllib  # noqa: F401

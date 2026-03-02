"""Text suffix policy for lint and normalization.

Responsibility: Provide the canonical set of text-like suffixes for tooling.
Usage: Import TEXT_SUFFIXES when scanning or normalizing text files.
Boundary: Constants only; no filesystem I/O.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TEXT_SUFFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

TEXT_SUFFIXES = {
    '.avdl',
    '.avsc',
    '.bat',
    '.capnp',
    '.cfg',
    '.cue',
    '.csv',
    '.dhall',
    '.fbs',
    '.hcl',
    '.ini',
    '.json',
    '.json5',
    '.jsonc',
    '.jsonnet',
    '.lock',
    '.markdown',
    '.md',
    '.mdx',
    '.nickel',
    '.proto',
    '.ps1',
    '.pxd',
    '.pxi',
    '.py',
    '.pyi',
    '.pyx',
    '.rst',
    '.sh',
    '.sql',
    '.star',
    '.toml',
    '.tsv',
    '.txt',
    '.xml',
    '.yaml',
    '.yml',
}

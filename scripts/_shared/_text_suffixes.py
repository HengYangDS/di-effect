"""Shared text file suffixes for lint and normalization checks.

Responsibility: Provide the canonical set of text-like suffixes for IO utilities.
Usage: Import `TEXT_SUFFIXES` when scanning or normalizing text files.
Boundary: Constants only; no IO.
"""

# ============================================================================
# Config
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

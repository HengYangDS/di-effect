"""A-share factor memmap ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_ingestion._memmap_storage.pipeline import build_memmap_poc
from examples.data_ingestion._memmap_storage.runner import _build_memmap_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_memmap_payload',
    'build_memmap_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_memmap_payload()
    print('payload:', payload)


if __name__ == '__main__':
    main()

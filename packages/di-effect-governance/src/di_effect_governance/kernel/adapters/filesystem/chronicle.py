"""Filesystem Chronicle-publisher adapter.

Responsibility: write Chronicle-ready governance runtime events as local JSON documents.
Usage: inject ``FilesystemChroniclePublisher`` into
``GovernanceRuntimeAdapters.chronicle_publisher``.
Boundary: local event JSON writing only; no Chronicle store compaction, mutation, or rollback.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_foundation.runtime.attrs import frozen

from .io import safe_filename_token
from .io import target_dir
from .io import write_json

# ============================================================================
# Types and Constants
# ============================================================================

CHRONICLE_EVENT_SCHEMA_VERSION = 'di-effect.governance.filesystem.chronicle-event.v1'

# ============================================================================
# Public API
# ============================================================================


@frozen
class FilesystemChroniclePublisher:
    """Publish Chronicle-ready event payloads as local JSON files."""

    root: str | Path
    sink_ref: str = 'var/chronicle/events'

    def publish_chronicle(self, chronicle_event: Mapping[str, object]) -> str:
        """Write one Chronicle-ready event JSON document and return its path ref."""
        output_dir = target_dir(self.root, self.sink_ref)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / chronicle_filename(chronicle_event)
        payload = dict(chronicle_event)
        payload.setdefault('schema_version', CHRONICLE_EVENT_SCHEMA_VERSION)
        write_json(output_path, payload)
        return str(output_path)


def chronicle_filename(chronicle_event: Mapping[str, object]) -> str:
    """Return the filename for one Chronicle-ready event."""
    token = (
        normalize_transition_runtime_text(chronicle_event.get('transition_id'))
        or normalize_transition_runtime_text(chronicle_event.get('event'))
        or 'chronicle.event'
    )
    return f'{safe_filename_token(token)}.json'

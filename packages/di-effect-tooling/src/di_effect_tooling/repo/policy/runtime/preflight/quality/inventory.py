"""Quality-inventory policy preflight probes.

Responsibility: skip quality-tool inventory artifact checks when input and output caches match.
Usage: import from the repo-policy runtime step registry.
Boundary: cache-hit detection only; artifact generation stays in quality-tool inventory runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.quality_tool_inventory.runtime.artifacts as quality_inventory
from di_effect_tooling.cli.runtime_support.cache import load_cache_entries
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.core import (
    bound_cache_entry_matches,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.entrypoints import (
    resolve_probe_payload,
)
from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import (
    PythonEntryPointProbeSpec,
)

# ============================================================================
# Types and Constants
# ============================================================================

_QUALITY_TOOL_INVENTORY_MODULE = 'di_effect_tooling.repo.quality_tool_inventory.cli.generate'
_QUALITY_TOOL_INVENTORY_PROBE = PythonEntryPointProbeSpec.from_authority(
    quality_inventory,
    module=_QUALITY_TOOL_INVENTORY_MODULE,
    required_payload_tokens=('--check',),
)

# ============================================================================
# Public API
# ============================================================================


def quality_tool_inventory_preflight_cache_hit(
    root: Path,
    step: dict,
    step_env: Dict[str, str],
) -> bool:
    """Return whether quality-tool inventory generation can be skipped from cache."""
    payload = resolve_probe_payload(step, step_env, spec=_QUALITY_TOOL_INVENTORY_PROBE)
    if payload is None:
        return False
    outputs = _outputs_from_payload(payload)
    if outputs is None:
        return False
    output_fingerprints = quality_inventory.compute_quality_tool_inventory_output_fingerprints(
        root,
        output_json=outputs[0],
        output_md=outputs[1],
    )
    if output_fingerprints is None:
        return False
    return bound_cache_entry_matches(
        root,
        step_env,
        binding=_QUALITY_TOOL_INVENTORY_PROBE.binding,
        load_entries=load_cache_entries,
        key=quality_inventory.CACHE_KEY,
        fingerprint=quality_inventory.compute_quality_tool_inventory_fingerprint(root),
        outputs=output_fingerprints,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _outputs_from_payload(payload: Sequence[str]) -> Optional[Sequence[Path]]:
    output_json = quality_inventory.DEFAULT_OUTPUT_JSON
    output_md = quality_inventory.DEFAULT_OUTPUT_MD
    index = 0
    tokens = list(payload)
    while index < len(tokens):
        arg_value = str(tokens[index])
        if arg_value == '--check':
            index += 1
            continue
        if arg_value == '--output':
            if index + 1 >= len(tokens):
                return None
            output_json = Path(str(tokens[index + 1]))
            index += 2
            continue
        if arg_value.startswith('--output='):
            output_json = Path(arg_value.split('=', 1)[1])
            index += 1
            continue
        if arg_value == '--output-md':
            if index + 1 >= len(tokens):
                return None
            output_md = Path(str(tokens[index + 1]))
            index += 2
            continue
        if arg_value.startswith('--output-md='):
            output_md = Path(arg_value.split('=', 1)[1])
            index += 1
            continue
        return None
    return (output_json, output_md)

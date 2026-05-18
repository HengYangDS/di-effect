"""Transition context artifact persistence.

Responsibility: write bounded workcell/capsule JSON artifacts for explicit local filesystem runs.
Usage: import from transition run assembly after the run payload has been projected.
Boundary: local filesystem artifact persistence only; no contract projection, provider execution,
rollback, mutation, or evidence classification.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping

# ============================================================================
# Types and Constants
# ============================================================================

TransitionCapsuleBuilder = Callable[[Mapping[str, object]], Mapping[str, object]]

# ============================================================================
# Public API
# ============================================================================


def publish_transition_context_artifacts(
    *,
    payload: Mapping[str, object],
    runtime_result: Mapping[str, object],
    capsule_builder: TransitionCapsuleBuilder,
) -> Mapping[str, object]:
    """Write transition workcell and capsule artifacts for a successful local apply run."""
    if runtime_result.get('status') != 'succeeded':
        return {}
    root = _local_runtime_root(runtime_result)
    sink_ref = str(runtime_result.get('sink_ref') or '').strip()
    if root is None or not sink_ref:
        return {}
    workcell = _mapping(payload.get('transition_workcell'))
    if not workcell:
        return {}
    run_id = str(workcell.get('run_id') or _mapping(payload.get('run')).get('run_id') or '')
    filename = f'{_safe_filename_token(run_id or "transition.run")}.json'
    workcell_ref = _write_context_artifact(
        root=root,
        sink_ref=sink_ref,
        kind='workcells',
        filename=filename,
        payload=workcell,
    )
    capsule_input = dict(payload)
    capsule_input['transition_context_refs'] = {
        'workcell_refs': [workcell_ref],
        'capsule_refs': [],
    }
    capsule_ref = _write_context_artifact(
        root=root,
        sink_ref=sink_ref,
        kind='capsules',
        filename=filename,
        payload=capsule_builder(capsule_input),
    )
    return {
        'workcell_refs': [workcell_ref],
        'capsule_refs': [capsule_ref],
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _write_context_artifact(
    *,
    root: Path,
    sink_ref: str,
    kind: str,
    filename: str,
    payload: Mapping[str, object],
) -> str:
    output_dir = _context_artifact_dir(root=root, sink_ref=sink_ref, kind=kind)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / filename
    write_json_mapping(output_path, payload, indent=2, sort_keys=True)
    return str(output_path)


def _context_artifact_dir(*, root: Path, sink_ref: str, kind: str) -> Path:
    sink_path = Path(sink_ref)
    if sink_path.is_absolute():
        return sink_path / kind
    return root / sink_path / kind


def _local_runtime_root(runtime_result: Mapping[str, object]) -> Optional[Path]:
    root_text = str(runtime_result.get('root') or '').strip()
    if not root_text:
        return None
    return Path(root_text)


def _safe_filename_token(value: object) -> str:
    text = normalize_transition_runtime_text(value)
    chars = []
    for char in text:
        if char.isalnum() or char in ('-', '_', '.'):
            chars.append(char)
        else:
            chars.append('_')
    return ''.join(chars) or 'transition.run'


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}

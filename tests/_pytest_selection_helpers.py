"""Pytest collection and label-classification helpers for repository tests."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool

# ============================================================================
# Test Data
# ============================================================================

_LABEL_AUDIT_SAMPLE_LIMIT = 10

# ============================================================================
# Private Helpers
# ============================================================================


def _truthy_env(name: str) -> bool:
    """Return whether the named environment variable is truthy."""
    return get_env_bool(name, default=False)


def _missing_env_vars(names: object) -> object:
    """Return the required environment variables that are currently unset."""
    missing = []
    for name in names:
        raw = get_env(name, default=None)
        if not raw:
            missing.append(name)
            continue
        normalized = raw.strip().lower()
        if normalized in ('0', 'false', 'no', 'off'):
            missing.append(name)
    return missing


def _missing_optional_modules(names: object) -> object:
    """Return the optional modules that are unavailable in the current interpreter."""
    missing = []
    for name in names:
        if importlib.util.find_spec(name) is None:
            missing.append(name)
    return missing


def _init_label_audit() -> Dict[str, object]:
    """Return one empty label-audit payload."""
    return {
        'total': 0,
        'missing_layer': 0,
        'missing_component': 0,
        'missing_module': 0,
        'missing_layer_samples': [],
        'missing_component_samples': [],
        'missing_module_samples': [],
    }


def _marker_values(marker: object, kw_key: str) -> List[str]:
    """Return ordered marker values from positional args and the selected keyword list."""
    if not marker:
        return []
    values = []
    if marker.args:
        values.extend(marker.args)
    values.extend(marker.kwargs.get(kw_key, []))
    ordered = []
    seen = set()
    for value in values:
        text = str(value).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        ordered.append(text)
    return ordered


def _append_limited(target: List[str], value: str, limit: int) -> None:
    """Append one sample when the capped sample budget still has room."""
    if len(target) >= limit:
        return
    target.append(value)


def _has_allure_label(item: object, label_type: str) -> bool:
    """Return whether one test item already defines the requested Allure label."""
    for marker in item.iter_markers(name='allure_label'):
        if marker.kwargs.get('label_type') == label_type and marker.args:
            return True
    return False


def _normalize_module_name(stem: str) -> str:
    """Normalize one pytest module stem into the canonical report label."""
    if stem.startswith('test_'):
        return stem[5:]
    return stem


def _resolve_layer_key(parts: object) -> object:
    """Resolve the canonical test layer from one normalized path-part sequence."""
    for key in ('unit', 'integration', 'e2e', 'property'):
        if key in parts:
            return key
    return None


def _resolve_component(parts: object, layer_key: object) -> object:
    """Resolve the component bucket that follows the layer segment in one test path."""
    if not layer_key:
        return None
    try:
        idx = parts.index(layer_key)
    except ValueError:
        return None
    if idx + 1 < len(parts):
        candidate = parts[idx + 1]
        if candidate.endswith('.py'):
            return None
        return candidate
    return None


def _resolve_item_metadata(item: object) -> Dict[str, Optional[str]]:
    """Resolve reporting metadata for one collected pytest item."""
    path = Path(str(item.fspath)).resolve()
    parts = [part.lower() for part in path.parts]
    layer_key = _resolve_layer_key(parts)
    if item.get_closest_marker('property'):
        layer_key = 'property'
    component = _resolve_component(parts, layer_key)
    module_name = _normalize_module_name(path.stem)
    return {
        'path': str(path),
        'layer': layer_key,
        'component': component,
        'module': module_name,
    }


def _get_item_metadata(item: object) -> Dict[str, Optional[str]]:
    """Return memoized reporting metadata for one collected pytest item."""
    meta = getattr(item, '_di_effect_meta', None)
    if meta is None:
        meta = _resolve_item_metadata(item)
        item._di_effect_meta = meta
    return meta


def _audit_item_labels(
    item: object, meta: Dict[str, Optional[str]], audit: Dict[str, object]
) -> None:
    """Accumulate label-audit counters for one collected pytest item."""
    audit['total'] = int(audit.get('total', 0)) + 1
    if not meta.get('layer'):
        audit['missing_layer'] = int(audit.get('missing_layer', 0)) + 1
        _append_limited(
            audit.setdefault('missing_layer_samples', []),
            item.nodeid,
            _LABEL_AUDIT_SAMPLE_LIMIT,
        )
    if meta.get('layer') in ('unit', 'property') and not meta.get('component'):
        audit['missing_component'] = int(audit.get('missing_component', 0)) + 1
        _append_limited(
            audit.setdefault('missing_component_samples', []),
            item.nodeid,
            _LABEL_AUDIT_SAMPLE_LIMIT,
        )
    if not meta.get('module'):
        audit['missing_module'] = int(audit.get('missing_module', 0)) + 1
        _append_limited(
            audit.setdefault('missing_module_samples', []),
            item.nodeid,
            _LABEL_AUDIT_SAMPLE_LIMIT,
        )


def _is_e2e_item(item: object) -> bool:
    """Return whether one collected pytest item belongs to the E2E layer."""
    if item.get_closest_marker('e2e'):
        return True
    path = Path(str(item.fspath)).resolve()
    parts = [part.lower() for part in path.parts]
    return _resolve_layer_key(parts) == 'e2e'


def _should_deselect_item(item: object, *, enable_property: bool) -> bool:
    """Return whether one collected pytest item should be deselected for this run."""
    path = Path(str(item.fspath)).resolve()
    parts = [part.lower() for part in path.parts]
    layer_key = _resolve_layer_key(parts)
    if _is_e2e_item(item) and not _truthy_env('DI_EFFECT_IT_REAL'):
        return True
    if not enable_property and (item.get_closest_marker('property') or layer_key == 'property'):
        return True
    requires_env = item.get_closest_marker('requires_env')
    if requires_env:
        required = _marker_values(requires_env, 'names')
        if _missing_env_vars(required):
            return True
    requires_optional = item.get_closest_marker('requires_optional')
    if requires_optional:
        required = _marker_values(requires_optional, 'modules')
        if _missing_optional_modules(required):
            return True
    return False


def _update_collection_state(state: object, items: object, deselected: object) -> None:
    """Refresh the public collection payload and label-audit cache."""
    if state is None:
        return
    collection = state['collection']
    collection['selected'] = len(items)
    collection['deselected'] = len(deselected)
    collection['total'] = collection['selected'] + collection['deselected']
    node_meta = state.get('_node_meta', {})
    label_audit = _init_label_audit()
    for item in items:
        meta = _get_item_metadata(item)
        node_meta[item.nodeid] = meta
        _audit_item_labels(item, meta, label_audit)
    state['_node_meta'] = node_meta
    state['label_audit'] = label_audit


def _apply_layer_markers(items: object) -> None:
    """Apply canonical layer markers derived from the collected item path."""
    for item in items:
        path = Path(str(item.fspath)).resolve()
        parts = [part.lower() for part in path.parts]
        if 'tests' in parts and 'unit' in parts:
            item.add_marker('unit')
        if 'tests' in parts and 'integration' in parts:
            item.add_marker('integration')
        if 'tests' in parts and 'e2e' in parts:
            item.add_marker('e2e')
        if 'tests' in parts and 'property' in parts:
            item.add_marker('property')

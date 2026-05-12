"""Policy loader strict-loading helpers.

Responsibility: assemble strict policy payloads and cache parsed policies.
Usage: import from policy runtimes that need strict TOML loading.
Boundary: strict loading only; scalar coercion lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import sys
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import TypeVar

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.config.loaders.formats.toml import parse_toml_mapping
from di_effect_tooling.package_resources import read_package_resource_text
from di_effect_tooling.package_resources import render_package_resource_id

from .paths import load_optional_toml_mapping
from .paths import resolve_default_policy_path
from .validation import merge_override_into_base
from .validation import validate_like_template

# ============================================================================
# Types and Constants
# ============================================================================

_PolicyT = TypeVar('_PolicyT')

# ============================================================================
# Public API
# ============================================================================


def load_toml_policy_strict(
    *,
    env_key: str,
    default_rel: Path,
    open_list_paths: Tuple[Tuple[str, ...], ...] = (),
) -> dict:
    """Load strict policy payload from default config and optional env override."""
    default_path = resolve_default_policy_path(default_rel=default_rel)
    try:
        default_payload = _load_toml_mapping_strict(
            default_path,
            label=f'default policy for {default_rel.as_posix()}',
        )
        raw = os.environ.get(env_key, '').strip()
        if not raw:
            return default_payload
        override_path = Path(raw).expanduser()
        if not override_path.is_absolute():
            override_path = Path.cwd().resolve() / override_path
        override_payload = _load_toml_mapping_strict(
            override_path.resolve(),
            label=f'override policy from {env_key}',
        )
        merged_payload = deepcopy(default_payload)
        merge_override_into_base(
            merged_payload,
            override_payload,
            path_parts=(),
            source=f'override policy from {env_key}',
        )
        validate_like_template(
            merged_payload,
            default_payload,
            path_parts=(),
            source=f'override policy from {env_key}',
            open_list_paths=open_list_paths,
        )
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    return merged_payload


def apply_toml_policy(
    apply_payload: Callable[[dict], _PolicyT],
    env_key: str,
    default_rel: Path,
    *,
    open_list_paths: Tuple[Tuple[str, ...], ...] = (),
) -> _PolicyT:
    """Load one strict TOML policy and project it through a module-owned parser."""
    return apply_payload(
        load_toml_policy_strict(
            env_key=env_key,
            default_rel=default_rel,
            open_list_paths=open_list_paths,
        )
    )


def toml_policy_values(
    apply_payload: Callable[[Dict[str, object], dict], object],
    env_key: str,
    default_rel: Path,
    *,
    open_list_paths: Tuple[Tuple[str, ...], ...] = (),
) -> Dict[str, object]:
    """Load one strict TOML policy into a fresh string-keyed value namespace."""
    values: Dict[str, object] = {}
    apply_payload(
        values,
        load_toml_policy_strict(
            env_key=env_key,
            default_rel=default_rel,
            open_list_paths=open_list_paths,
        ),
    )
    return values


def load_parsed_toml_policy(
    *,
    root: Optional[Path],
    env_key: str,
    default_rel: Path,
    parse_policy: Callable[[dict], _PolicyT],
    error_label: str,
    open_list_paths: Tuple[Tuple[str, ...], ...] = (),
) -> _PolicyT:
    """Load, cache, and parse one TOML policy into a typed object."""
    if root is None:
        return _load_default_parsed_toml_policy(
            env_key=env_key,
            default_rel=default_rel,
            parse_policy=parse_policy,
            open_list_paths=open_list_paths,
            override_token=os.environ.get(env_key, '').strip(),
        )
    return _load_root_parsed_toml_policy(
        root=Path(root).resolve(),
        default_rel=default_rel,
        parse_policy=parse_policy,
        error_label=error_label,
    )


def load_toml_pkgdata_profile_strict(
    *,
    package: str,
    pkgdata_rel: Tuple[str, ...],
    default_rel: Path,
    env_key: Optional[str] = None,
    open_list_paths: Tuple[Tuple[str, ...], ...] = (),
    normalize_override_payload: Optional[
        Callable[[Dict[object, object]], Dict[object, object]]
    ] = None,
) -> dict:
    """Load one layered TOML profile from pkgdata baseline plus optional repo override."""
    try:
        default_payload = _load_toml_pkgdata_strict(
            package=package,
            rel_parts=pkgdata_rel,
            label='default pkgdata profile',
        )
        raw = str(os.environ.get(str(env_key), '')).strip() if env_key else ''
        if raw:
            override_path = Path(raw).expanduser()
            if not override_path.is_absolute():
                override_path = Path.cwd().resolve() / override_path
            override_payload: Dict[object, object] = _load_toml_mapping_strict(
                override_path.resolve(),
                label=f'override profile from {env_key}',
            )
            override_source = f'override profile from {env_key}'
        else:
            override_path = resolve_default_policy_path(default_rel=default_rel)
            repo_override_payload = load_optional_toml_mapping(override_path)
            if repo_override_payload is None:
                return default_payload
            override_payload = repo_override_payload
            override_source = f'repo profile override {default_rel.as_posix()}'
        if normalize_override_payload is not None:
            override_payload = normalize_override_payload(deepcopy(override_payload))
        merged_payload = deepcopy(default_payload)
        merge_override_into_base(
            merged_payload,
            override_payload,
            path_parts=(),
            source=override_source,
        )
        validate_like_template(
            merged_payload,
            default_payload,
            path_parts=(),
            source=override_source,
            open_list_paths=open_list_paths,
        )
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    return merged_payload


def stabilize_current_module_spec(namespace: Dict[str, object]) -> None:
    """Ensure the current module advertises a reloadable spec keyed by ``__name__``."""
    module_name = str(namespace.get('__name__') or '').strip()
    module_file = str(namespace.get('__file__') or '').strip()
    current_spec = namespace.get('__spec__')
    current_name = str(getattr(current_spec, 'name', '') or '').strip()
    if not module_name or not module_file:
        return
    if current_spec is not None and current_name == module_name:
        return
    replacement = importlib.util.spec_from_file_location(module_name, module_file)
    if replacement is None:
        return
    namespace['__spec__'] = replacement
    namespace['__loader__'] = replacement.loader
    namespace['__package__'] = module_name.rpartition('.')[0]


def bind_lazy_policy_attributes(
    namespace: Dict[str, object],
    *,
    names: Tuple[str, ...],
    values_loader: Callable[[], Dict[str, object]],
) -> Callable[[], Dict[str, object]]:
    """Bind lazy policy module attributes through one shared module protocol."""
    attribute_names = tuple(names)
    for attribute_name in attribute_names:
        namespace.pop(attribute_name, None)

    @lru_cache(maxsize=1)
    def _default_policy_values() -> Dict[str, object]:
        stabilize_current_module_spec(namespace)
        return dict(values_loader())

    if sys.version_info < (3, 7):
        namespace.update(_default_policy_values())
        return _default_policy_values

    def _getattr(name: str) -> object:
        if name not in attribute_names:
            module_name = str(namespace.get('__name__') or '<unknown>')
            msg = f'module {module_name!r} has no attribute {name!r}'
            raise AttributeError(msg)
        return _default_policy_values()[name]

    def _dir() -> list:
        return sorted(set(namespace) | set(attribute_names))

    namespace['__getattr__'] = _getattr
    namespace['__dir__'] = _dir
    return _default_policy_values


def bind_lazy_toml_policy_attributes(
    namespace: Dict[str, object],
    *,
    names: Tuple[str, ...],
    env_key: str,
    default_rel: Path,
    apply_payload: Callable[[Dict[str, object], dict], None],
    open_list_paths: Tuple[Tuple[str, ...], ...] = (),
) -> Callable[[], Dict[str, object]]:
    """Bind lazy attributes loaded from one strict TOML policy file."""

    def _load_policy_values() -> Dict[str, object]:
        return toml_policy_values(
            apply_payload,
            env_key,
            default_rel,
            open_list_paths=open_list_paths,
        )

    return bind_lazy_policy_attributes(
        namespace,
        names=names,
        values_loader=_load_policy_values,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=None)
def _load_default_parsed_toml_policy(
    *,
    env_key: str,
    default_rel: Path,
    parse_policy: Callable[[dict], _PolicyT],
    open_list_paths: Tuple[Tuple[str, ...], ...],
    override_token: str,
) -> _PolicyT:
    _ = override_token
    payload = load_toml_policy_strict(
        env_key=env_key,
        default_rel=default_rel,
        open_list_paths=open_list_paths,
    )
    return parse_policy(payload)


@lru_cache(maxsize=None)
def _load_root_parsed_toml_policy(
    *,
    root: Path,
    default_rel: Path,
    parse_policy: Callable[[dict], _PolicyT],
    error_label: str,
) -> _PolicyT:
    policy_path = root / default_rel
    try:
        payload = load_toml_mapping(policy_path, encoding='utf-8')
    except (OSError, TypeError, ValueError) as exc:
        message = f'Failed to parse {error_label} at {policy_path}: {exc}'
        raise ValueError(message) from exc
    return parse_policy(payload)


def _load_toml_mapping_strict(path: Path, *, label: str) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f'{label} not found: {path}')
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except FileNotFoundError as exc:
        raise FileNotFoundError(f'{label} not found: {path}') from exc
    except TypeError as exc:
        raise TypeError(f'{label} must contain a TOML table root: {path}') from exc
    except Exception as exc:
        raise ValueError(f'{label} is invalid TOML: {path}') from exc


def _load_toml_pkgdata_strict(*, package: str, rel_parts: Tuple[str, ...], label: str) -> dict:
    resource_id = render_package_resource_id(package, rel_parts)
    try:
        content = read_package_resource_text(
            package,
            rel_parts,
            required=True,
            missing_prefix=f'{label} not found',
            missing_target=resource_id,
            encoding='utf-8',
        )
        return parse_toml_mapping(content or '')
    except FileNotFoundError as exc:
        raise FileNotFoundError(f'{label} not found: {resource_id}') from exc
    except TypeError as exc:
        raise TypeError(f'{label} must contain a TOML table root: {resource_id}') from exc
    except Exception as exc:
        raise ValueError(f'{label} is invalid TOML: {resource_id}') from exc

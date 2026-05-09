"""JSON artifact writing option resolution."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional

from di_effect_tooling.repo.runtime.artifacts.writing.model import JsonWriteOptions

# ============================================================================
# Types and Constants
# ============================================================================

_JSON_WRITE_OPTION_KEYS = frozenset(
    {
        'default',
        'encoding',
        'ensure_ascii',
        'ensure_parent',
        'indent',
        'mode',
        'newline',
        'sort_keys',
    }
)

# ============================================================================
# Public API
# ============================================================================


def resolve_document_pair_options(
    *,
    options: Optional[JsonWriteOptions],
    kwargs: Dict[str, Any],
) -> JsonWriteOptions:
    """Return JSON document write options for paired JSON-plus-text writers."""
    return resolve_json_write_options(
        options=options,
        kwargs=kwargs,
        sort_keys_default=False,
    )


def resolve_json_write_options(
    *,
    options: Optional[JsonWriteOptions],
    kwargs: Dict[str, Any],
    sort_keys_default: bool = True,
) -> JsonWriteOptions:
    """Return canonical JSON write options from keyword inputs."""
    if options is not None and kwargs:
        raise TypeError(
            'artifact JSON writers do not accept options with additional keyword overrides'
        )
    unexpected = tuple(sorted(set(kwargs).difference(_JSON_WRITE_OPTION_KEYS)))
    if unexpected:
        label = 'keyword argument' if len(unexpected) == 1 else 'keyword arguments'
        raise TypeError(f'artifact JSON writers got unexpected {label}: {", ".join(unexpected)}')
    if options is not None:
        return options
    option_data = dict(kwargs)
    option_data.setdefault('sort_keys', sort_keys_default)
    return JsonWriteOptions(**option_data)


def json_write_kwargs(options: JsonWriteOptions) -> Dict[str, Any]:
    """Return writer kwargs for one JSON write option payload."""
    return {
        'default': options.default,
        'encoding': options.encoding,
        'ensure_ascii': options.ensure_ascii,
        'ensure_parent': options.ensure_parent,
        'indent': options.indent,
        'mode': options.mode,
        'newline': options.newline,
        'sort_keys': options.sort_keys,
    }

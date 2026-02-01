"""Collection helpers with optional bidict."""

from typing import Any

from di_effect_core.optional import optional

BIDICT = optional('bidict')


def bidict(*args: Any, **kwargs: Any) -> Any:
    """Create a bidict instance (requires bidict)."""
    module = BIDICT.require('bidict')
    return module.bidict(*args, **kwargs)

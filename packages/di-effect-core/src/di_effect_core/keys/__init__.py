"""Lazy public access for dependency key types."""


def __getattr__(name: str) -> object:
    """Return public key types without import-time package forwarding."""
    if name in {'DepKey', 'NameKey', 'TypeKey'}:
        from di_effect_core.keys.core import DepKey
        from di_effect_core.keys.core import NameKey
        from di_effect_core.keys.core import TypeKey

        return {'DepKey': DepKey, 'NameKey': NameKey, 'TypeKey': TypeKey}[name]
    raise AttributeError(name)

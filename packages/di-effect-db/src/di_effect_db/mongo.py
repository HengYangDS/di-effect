"""MongoDB adapter helpers for di-effect."""

from typing import Any
from typing import Optional

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional

__all__ = [
    'create_mongo_client',
]

MONGO = optional('pymongo')


def create_mongo_client(
    uri: str,
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a MongoDB client using PyMongo."""
    uri = normalize_non_empty_str(uri, field='uri')
    driver = module or MONGO.require('mongo')
    client_factory = getattr(driver, 'MongoClient', None)
    if not callable(client_factory):
        raise AttributeError('pymongo MongoClient not found')
    return client_factory(uri, **kwargs)

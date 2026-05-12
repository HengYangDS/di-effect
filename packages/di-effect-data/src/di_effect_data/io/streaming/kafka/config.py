"""Kafka streaming configuration parsing helpers.

Responsibility: Normalize Kafka source metadata into a validated runtime configuration.
Usage: Import from Kafka source readers, step builders, and focused tests.
Boundary: Configuration parsing only; consumer creation and event decoding live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_KAFKA
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY

# ============================================================================
# Types and Constants
# ============================================================================

_Metadata = Mapping[str, object]

# ============================================================================
# Public API
# ============================================================================


@frozen
class KafkaSourceConfig:
    """Normalized Kafka source config."""

    topics: Tuple[str, ...]
    bootstrap_servers: str
    group_id: Optional[str] = None
    max_messages: int = 1000
    timeout_s: float = 1.0
    value_format: str = 'auto'

    def __attrs_post_init__(self) -> None:
        """Validate normalized Kafka source config fields."""
        if not self.topics:
            raise ValueError('topics must be non-empty')
        for topic in self.topics:
            normalize_non_empty_str(topic, field='topic')
        normalize_non_empty_str(self.bootstrap_servers, field='bootstrap_servers')
        if self.group_id is not None:
            normalize_non_empty_str(self.group_id, field='group_id')
        if self.max_messages <= 0:
            raise ValueError('max_messages must be positive')
        if self.timeout_s < 0:
            raise ValueError('timeout_s must be non-negative')


def parse_kafka_source_config(metadata: _Metadata) -> KafkaSourceConfig:
    """Parse metadata into a normalized Kafka source config."""
    if not isinstance(metadata, MappingABC):
        raise TypeError('metadata must be a mapping')
    raw_params = metadata.get(SOURCE_PARAMS_KEY)
    if raw_params is None:
        params: _Metadata = {}
    elif isinstance(raw_params, MappingABC):
        params = cast(_Metadata, raw_params)
    else:
        message = f'{SOURCE_PARAMS_KEY} must be a mapping'
        raise TypeError(message)

    bootstrap = params.get('bootstrap_servers')
    topics_value = params.get('topics')
    uri = metadata.get(SOURCE_URI_KEY)
    if uri and not bootstrap:
        bootstrap, parsed_topics = _parse_kafka_uri(str(uri))
        if topics_value is None and parsed_topics:
            topics_value = parsed_topics

    if not bootstrap:
        raise ValueError('kafka bootstrap_servers is required')
    if topics_value is None:
        raise ValueError('kafka topics are required')
    topics = _parse_topics(topics_value)

    group_id = params.get('group_id')
    max_messages = int(str(params.get('max_messages', 1000)))
    timeout_ms = float(str(params.get('timeout_ms', 1000)))
    timeout_s = float(str(params.get('timeout_s', timeout_ms / 1000.0)))
    value_format = str(params.get('value.format') or params.get('value_format') or 'auto').lower()
    return KafkaSourceConfig(
        topics=topics,
        bootstrap_servers=str(bootstrap),
        group_id=str(group_id) if group_id is not None else None,
        max_messages=max_messages,
        timeout_s=timeout_s,
        value_format=value_format,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_topics(value: object) -> Tuple[str, ...]:
    if isinstance(value, (list, tuple)):
        topics = [normalize_non_empty_str(item, field='topic') for item in value]
        if not topics:
            raise ValueError('topics must be non-empty')
        return tuple(topics)
    if isinstance(value, str):
        parts = [item.strip() for item in value.split(',') if item.strip()]
        if not parts:
            raise ValueError('topics must be non-empty')
        return tuple(parts)
    raise TypeError('topics must be a list or comma-separated string')


def _parse_kafka_uri(uri: str) -> Tuple[str, Tuple[str, ...]]:
    uri = normalize_non_empty_str(uri, field=SOURCE_URI_KEY)
    if '://' not in uri:
        return uri, ()

    from urllib.parse import parse_qs
    from urllib.parse import urlparse

    parsed = urlparse(uri)
    if parsed.scheme and parsed.scheme != CONNECTOR_KAFKA:
        return uri, ()
    bootstrap = parsed.netloc or parsed.path
    path = parsed.path.lstrip('/')
    topics: Tuple[str, ...] = ()
    if path:
        topics = _parse_topics(path.replace('/', ','))
    else:
        query = parse_qs(parsed.query or '')
        if 'topics' in query:
            topics = _parse_topics(','.join(query.get('topics') or []))
        elif 'topic' in query:
            topics = _parse_topics(','.join(query.get('topic') or []))
    return bootstrap, topics

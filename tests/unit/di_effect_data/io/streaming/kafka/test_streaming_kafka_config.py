"""Tests for Kafka streaming config parsing."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.io.streaming.kafka.config import KafkaSourceConfig
from di_effect_data.io.streaming.kafka.config import parse_kafka_source_config

# ============================================================================
# Tests
# ============================================================================


def test_parse_kafka_source_config_from_params() -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 5,
            'timeout_s': 0.5,
            'value.format': 'json',
        }
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'
    assert config.topics == ('orders',)
    assert config.max_messages == 5
    assert config.timeout_s == 0.5
    assert config.value_format == 'json'


def test_parse_kafka_source_config_errors() -> None:
    with pytest.raises(ValueError):
        parse_kafka_source_config({'source.params': {'bootstrap_servers': 'x'}})
    with pytest.raises(ValueError):
        parse_kafka_source_config({'source.params': {'topics': ['orders']}})
    with pytest.raises(TypeError):
        parse_kafka_source_config({'source.params': 'bad'})  # type: ignore[arg-type]


def test_parse_kafka_source_config_from_uri() -> None:
    meta = {
        'source.uri': 'kafka://localhost:9092/orders',
        'source.params': {},
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'
    assert config.topics == ('orders',)


def test_parse_kafka_source_config_from_uri_query_param() -> None:
    meta = {
        'source.uri': 'kafka://localhost:9092?topic=orders',
        'source.params': None,
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'
    assert config.topics == ('orders',)


def test_parse_kafka_source_config_from_uri_topics_query() -> None:
    meta = {
        'source.uri': 'kafka://localhost:9092?topics=orders,events',
        'source.params': {},
    }
    config = parse_kafka_source_config(meta)
    assert config.topics == ('orders', 'events')


def test_parse_kafka_source_config_uri_query_without_topics() -> None:
    meta = {
        'source.uri': 'kafka://localhost:9092?foo=bar',
        'source.params': {
            'topics': ['orders'],
        },
    }
    config = parse_kafka_source_config(meta)
    assert config.topics == ('orders',)


def test_parse_kafka_source_config_uri_without_scheme() -> None:
    meta = {
        'source.uri': 'localhost:9092',
        'source.params': {
            'topics': ['orders'],
        },
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'


def test_parse_kafka_source_config_non_kafka_scheme() -> None:
    meta = {
        'source.uri': 'http://localhost:9092',
        'source.params': {
            'topics': ['orders'],
        },
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'http://localhost:9092'


def test_parse_kafka_source_config_timeout_ms() -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': 'orders',
            'timeout_ms': 250,
        }
    }
    config = parse_kafka_source_config(meta)
    assert config.timeout_s == 0.25


def test_parse_kafka_source_config_invalid_metadata_type() -> None:
    with pytest.raises(TypeError):
        parse_kafka_source_config(['bad'])  # type: ignore[arg-type]


def test_parse_kafka_source_config_rejects_empty_topics() -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': '',
        }
    }
    with pytest.raises(ValueError):
        parse_kafka_source_config(meta)


def test_parse_kafka_source_config_rejects_invalid_topics_type() -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': 123,
        }
    }
    with pytest.raises(TypeError):
        parse_kafka_source_config(meta)


def test_parse_kafka_source_config_rejects_empty_topics_list() -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': [],
        }
    }
    with pytest.raises(ValueError):
        parse_kafka_source_config(meta)


def test_kafka_source_config_validation_errors() -> None:
    with pytest.raises(ValueError):
        KafkaSourceConfig(topics=(), bootstrap_servers='localhost:9092')
    with pytest.raises(ValueError):
        KafkaSourceConfig(topics=('orders',), bootstrap_servers='localhost:9092', max_messages=0)
    with pytest.raises(ValueError):
        KafkaSourceConfig(topics=('orders',), bootstrap_servers='localhost:9092', timeout_s=-1.0)

    config = KafkaSourceConfig(
        topics=('orders',),
        bootstrap_servers='localhost:9092',
        group_id='group-1',
    )
    assert config.group_id == 'group-1'

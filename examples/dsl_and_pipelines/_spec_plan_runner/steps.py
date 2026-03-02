"""Step definitions for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

import functools
from typing import Dict
from typing import List

from di_effect_data.pipeline.steps import step
from di_effect_stdlib.logging.output import ConsoleOutput

# ============================================================================
# Public API
# ============================================================================


@step
def extract_data(source: str) -> List[Dict[str, object]]:
    """Extract data from source."""
    _output().info('extract_data', source=source)
    return [
        {'id': 1, 'value': 100, 'category': 'A'},
        {'id': 2, 'value': 200, 'category': 'B'},
        {'id': 3, 'value': 150, 'category': 'A'},
    ]


@step
def transform_data(records: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Transform data by adding computed field."""
    _output().info('transform_data', records=len(records))
    return [{**record, 'doubled': record['value'] * 2} for record in records]


@step
def filter_category(records: List[Dict[str, object]], category: str) -> List[Dict[str, object]]:
    """Filter records by category."""
    filtered = [record for record in records if record['category'] == category]
    _output().info('filter_category', records=len(filtered), category=category)
    return filtered


@step
def load_data(records: List[Dict[str, object]], destination: str) -> int:
    """Load data to destination."""
    output = _output()
    output.info('load_data', records=len(records), destination=destination)
    for record in records:
        output.info('record', record=record)
    return len(records)


# ============================================================================
# Helpers
# ============================================================================


@functools.lru_cache(maxsize=1)
def _output() -> ConsoleOutput:
    """Return shared output emitter."""
    return ConsoleOutput('di-effect.examples.spec_plan_runner')

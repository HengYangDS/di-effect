"""Step definitions for the spec/plan/runner example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.markers.injection import Param
from di_effect_data.pipeline.dsl.steps import step
from examples._runtime.output import example_output

# ============================================================================
# Public API
# ============================================================================


@step(outputs=('raw_records',))
def extract_data(source: Param[str]) -> list[dict[str, object]]:
    """Extract data from source."""
    example_output('di-effect.examples.spec_plan_runner').info('extract_data', source=source)
    return [
        {'id': 1, 'value': 100, 'category': 'A'},
        {'id': 2, 'value': 200, 'category': 'B'},
        {'id': 3, 'value': 150, 'category': 'A'},
    ]


@step(inputs=('raw_records',), outputs=('transformed_records',))
def transform_data(raw_records: Param[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Transform data by adding computed field."""
    example_output('di-effect.examples.spec_plan_runner').info(
        'transform_data', records=len(raw_records)
    )
    return [{**record, 'doubled': record['value'] * 2} for record in raw_records]


@step(inputs=('transformed_records',), outputs=('filtered_records',))
def filter_category(
    transformed_records: Param[list[dict[str, object]]],
    category: Param[str],
) -> list[dict[str, object]]:
    """Filter records by category."""
    filtered = [record for record in transformed_records if record['category'] == category]
    example_output('di-effect.examples.spec_plan_runner').info(
        'filter_category', records=len(filtered), category=category
    )
    return filtered


@step(inputs=('filtered_records',))
def load_data(filtered_records: Param[list[dict[str, object]]], destination: Param[str]) -> int:
    """Load data to destination."""
    output = example_output('di-effect.examples.spec_plan_runner')
    output.info('load_data', records=len(filtered_records), destination=destination)
    for record in filtered_records:
        output.info('record', record=record)
    return len(filtered_records)

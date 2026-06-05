"""E2E tests for quant daily pipeline."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from tests._allure import attach_csv_rows
from tests._allure import attach_json
from tests._allure import attach_markdown
from tests._allure import epic
from tests._allure import feature
from tests._allure import severity
from tests._allure import step
from tests._allure import story

# ============================================================================
# Test Data
# ============================================================================

EXAMPLES_REASON = 'data platform examples are not available'

# ============================================================================
# Private Helpers
# ============================================================================


def _truthy_env(name: str) -> bool:
    """Return truthy env."""
    return get_env_bool(name, default=False)


def _load_quant_daily_payload_builder() -> object:
    module = pytest.importorskip(
        'examples.data_platform.quant._daily_factor_pipeline._e2e.runners',
        reason=EXAMPLES_REASON,
    )
    return module._build_quant_daily_e2e_payload


# ============================================================================
# Tests
# ============================================================================


@epic('quant-platform')
@feature('data-platform')
@story('quant-daily-e2e')
@severity('critical')
@pytest.mark.requires_env(
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MYSQL_USER',
    'DI_EFFECT_IT_MYSQL_PASSWORD',
    'DI_EFFECT_IT_MYSQL_DATABASE',
)
@pytest.mark.requires_optional('pymysql')
@pytest.mark.e2e
def test_quant_daily_e2e_example() -> None:
    build_quant_daily_e2e_payload = _load_quant_daily_payload_builder()
    if _truthy_env('DI_EFFECT_E2E_USE_DOLPHINDB'):
        if not get_env('DI_EFFECT_IT_DOLPHINDB_URL', default=None):
            raise RuntimeError(
                'DI_EFFECT_IT_DOLPHINDB_URL is required when DI_EFFECT_E2E_USE_DOLPHINDB=1'
            )
        if not optional_available(optional('dolphindb')):
            raise RuntimeError('dolphindb is required when DI_EFFECT_E2E_USE_DOLPHINDB=1')

    with step('run a-share daily e2e pipeline'):
        payload = build_quant_daily_e2e_payload()
    attach_json('payload', payload)
    attach_markdown('mermaid', payload['mermaid'])
    attach_json('checkpoint', payload['checkpoint'])
    attach_json('watermark', payload['watermark'])
    attach_markdown('as_of_ts', f'as_of_ts={payload["as_of_ts"]}')
    if payload.get('quality_snapshot'):
        attach_json('quality_snapshot', payload['quality_snapshot'])
    if payload.get('quality_factor'):
        attach_json('quality_factor', payload['quality_factor'])
    if payload.get('factor_sample'):
        attach_csv_rows('factor_sample', payload['factor_sample'])
    if payload.get('zipper_sample'):
        attach_json('zipper_sample', payload['zipper_sample'])

    assert payload['name'] == 'a_share_daily_e2e'
    assert payload['rows_in'] == 6
    assert payload['cdc_events'] == 4
    assert payload['zipper_rows'] == 9
    assert payload['factor_rows'] == 5
    assert payload['quality_snapshot']['ok'] is True
    assert payload['quality_factor']['ok'] is True
    assert payload['as_of_ts'].endswith('T16:00:00')
    assert payload['checkpoint']
    assert payload['watermark']
    assert payload['sinks_written']['zipper'] is True
    assert payload['sinks_written']['factor_csv'] is True
    assert payload['sinks_written']['checkpoint'] is True
    assert payload['sinks_written']['watermark'] is True

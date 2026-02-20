"""E2E tests for quant daily pipeline."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os

import pytest

if importlib.util.find_spec('examples.data_platform') is None:
    pytest.skip('data platform examples are not available', allow_module_level=True)

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_e2e_payload
from tests._allure import attach_csv_rows
from tests._allure import attach_json
from tests._allure import attach_markdown
from tests._allure import epic
from tests._allure import feature
from tests._allure import severity
from tests._allure import step
from tests._allure import story

# ============================================================================
# Helpers
# ============================================================================


def _truthy_env(name: str) -> bool:
    """Return truthy env."""
    raw = os.getenv(name, '')
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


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
def test_quant_daily_e2e_example():
    if _truthy_env('DI_EFFECT_E2E_USE_DOLPHINDB'):
        if not os.getenv('DI_EFFECT_IT_DOLPHINDB_URL'):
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

"""Emit a sample OpenLineage event to Marquez."""

import json
from urllib.request import Request
from urllib.request import urlopen

from di_effect_governance.openlineage import openlineage_run_event


def main() -> int:
    event = openlineage_run_event(
        'COMPLETE',
        run_id='run-2026-02-05',
        job_name='a_share_daily_e2e',
        inputs=('mysql.a_share_daily',),
        outputs=('ddb.a_share_daily_zipper', 'factor_daily'),
    )
    payload = json.dumps(event).encode('utf-8')
    request = Request(
        'http://localhost:5000/api/v1/lineage',
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urlopen(request) as response:
        response.read()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

"""Export a fine-grained DolphinScheduler payload from PipelineSpec."""

import argparse
import json
import os
from pathlib import Path
from typing import Optional

from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter
from examples.data_platform.quant_daily_e2e import build_quant_daily_pipeline


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.getenv(name)
    if value:
        return value
    return default


def _build_spec(trade_date: str) -> object:
    return build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=trade_date,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description='Export DolphinScheduler payload')
    parser.add_argument('--trade-date', default=_env('DI_EFFECT_E2E_TRADE_DATE', '2026-01-02'))
    parser.add_argument('--output', default=_env('DI_EFFECT_DS_EXPORT_PATH', 'dolphinscheduler_payload.json'))
    parser.add_argument('--base-url', default=_env('DI_EFFECT_DS_BASE_URL'))
    parser.add_argument('--project-code', default=_env('DI_EFFECT_DS_PROJECT_CODE'))
    parser.add_argument('--token', default=_env('DI_EFFECT_DS_TOKEN'))
    args = parser.parse_args()

    spec = _build_spec(args.trade_date)
    adapter = DolphinSchedulerAdapter(
        base_url=args.base_url,
        project_code=args.project_code,
        token=args.token,
    )
    export_format = 'payload' if args.base_url and args.project_code else 'dict'
    payload = adapter.export(spec, export_format=export_format)
    output_path = Path(args.output)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding='utf-8')
    print(f'Wrote DolphinScheduler export to {output_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

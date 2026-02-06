"""Export a fine-grained DolphinScheduler payload from PipelineSpec."""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT = REPO_ROOT / 'var' / 'artifacts' / 'dolphinscheduler' / 'quant_daily_payload.json'


def _bootstrap_pythonpath() -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    packages_dir = REPO_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


_bootstrap_pythonpath()

from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter  # noqa: E402
from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_pipeline  # noqa: E402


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
    parser.add_argument('--output', default=_env('DI_EFFECT_DS_EXPORT_PATH', str(DEFAULT_OUTPUT)))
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
    if not output_path.is_absolute():
        output_path = (REPO_ROOT / output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding='utf-8')
    print(f'Wrote DolphinScheduler export to {output_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

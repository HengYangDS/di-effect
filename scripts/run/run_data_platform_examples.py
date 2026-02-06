"""Run data platform example scripts with the repo PYTHONPATH."""

import argparse
import subprocess
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import load_env_file  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._script_utils import resolve_env_file  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run di-effect data platform examples.')
    parser.add_argument('--include-e2e', action='store_true')
    parser.add_argument('--verbose-output', action='store_true')
    parser.add_argument('--env-file', default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = repo_root()
    env = apply_pythonpath()

    if args.include_e2e:
        env_file = resolve_env_file(root, args.env_file)
        if env_file:
            env.update(load_env_file(env_file))
        if env.get('DI_EFFECT_IT_DOLPHINDB_URL') and not env.get('DI_EFFECT_E2E_USE_DOLPHINDB'):
            env['DI_EFFECT_E2E_USE_DOLPHINDB'] = '1'

    if args.verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')
        if args.include_e2e:
            print('E2E env loaded from .env.integration.local/.example (override via --env-file).')

    examples = [
        root / 'examples' / 'data_platform' / 'ingestion' / 'db_object_store_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'object_store_ingestion_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'redis_snapshot_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'rdbms_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'memmap_poc.py',
        root / 'examples' / 'data_platform' / 'ingestion' / 'dolphindb_to_memmap_poc.py',
        root / 'examples' / 'data_platform' / 'scenarios' / 'a_share_fundamental_pit_poc.py',
        root / 'examples' / 'data_platform' / 'scenarios' / 'a_share_minute_poc.py',
        root / 'examples' / 'data_platform' / 'scenarios' / 'a_share_tick_snapshot_poc.py',
        root / 'examples' / 'data_platform' / 'cdc' / 'cdc_pit_poc.py',
        root / 'examples' / 'data_platform' / 'cdc' / 'binlog_cdc_pit_poc.py',
        root / 'examples' / 'data_platform' / 'fusion' / 'multi_sink_poc.py',
        root / 'examples' / 'data_platform' / 'fusion' / 'multi_source_fusion_poc.py',
        root / 'examples' / 'data_platform' / 'fusion' / 'multi_source_pit_poc.py',
        root / 'examples' / 'data_platform' / 'governance' / 'datahub_emit_poc.py',
        root / 'examples' / 'data_platform' / 'governance' / 'data_map_quality_lineage_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage1_monitoring_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage2_governance_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage3_streaming_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage4_compliance_cost_poc.py',
        root / 'examples' / 'data_platform' / 'stages' / 'stage5_feature_store_poc.py',
    ]
    if args.include_e2e:
        examples.append(root / 'examples' / 'data_platform' / 'e2e' / 'quant_daily_e2e.py')

    for path in examples:
        if not path.exists():
            raise FileNotFoundError(f'Example not found: {path}')
        print(f'Running {path}')
        exit_code = subprocess.run([sys.executable, str(path)], check=False, env=env, cwd=str(root)).returncode
        if exit_code != 0:
            return exit_code

    print('Data platform examples completed successfully.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

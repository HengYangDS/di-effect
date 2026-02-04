"""Run data platform example scripts with the repo PYTHONPATH."""

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _script_utils import apply_pythonpath  # noqa: E402
from _script_utils import repo_root  # noqa: E402


def _load_env_file(path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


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
        env_file = Path(args.env_file) if args.env_file else None
        if env_file is None:
            candidate = root / '.env.integration.local'
            env_file = candidate if candidate.exists() else root / '.env.integration.example'
        else:
            env_file = env_file.resolve()
        env.update(_load_env_file(env_file))
        if env.get('DI_EFFECT_IT_DOLPHINDB_URL') and not env.get('DI_EFFECT_E2E_USE_DOLPHINDB'):
            env['DI_EFFECT_E2E_USE_DOLPHINDB'] = '1'

    if args.verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')
        if args.include_e2e:
            print('E2E env loaded from .env.integration.local/.example (override via --env-file).')

    examples = [
        root / 'examples' / 'data_platform' / 'multi_sink_poc.py',
        root / 'examples' / 'data_platform' / 'db_object_store_poc.py',
        root / 'examples' / 'data_platform' / 'object_store_ingestion_poc.py',
        root / 'examples' / 'data_platform' / 'redis_snapshot_poc.py',
        root / 'examples' / 'data_platform' / 'rdbms_poc.py',
        root / 'examples' / 'data_platform' / 'memmap_poc.py',
        root / 'examples' / 'data_platform' / 'multi_source_fusion_poc.py',
        root / 'examples' / 'data_platform' / 'multi_source_pit_poc.py',
        root / 'examples' / 'data_platform' / 'cdc_pit_poc.py',
        root / 'examples' / 'data_platform' / 'binlog_cdc_pit_poc.py',
        root / 'examples' / 'data_platform' / 'stage1_monitoring_poc.py',
        root / 'examples' / 'data_platform' / 'stage2_governance_poc.py',
        root / 'examples' / 'data_platform' / 'stage3_streaming_poc.py',
        root / 'examples' / 'data_platform' / 'stage4_compliance_cost_poc.py',
    ]
    if args.include_e2e:
        examples.append(root / 'examples' / 'data_platform' / 'quant_daily_e2e.py')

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

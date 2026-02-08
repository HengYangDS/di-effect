"""Run data platform example scripts with the repo PYTHONPATH."""

import argparse
from datetime import datetime
from datetime import timezone
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import load_env_file  # noqa: E402
from scripts._shared._script_utils import package_src_paths  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._script_utils import resolve_env_file  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run di-effect data platform examples.')
    parser.add_argument('--include-e2e', action='store_true')
    parser.add_argument('--verbose-output', action='store_true')
    parser.add_argument('--env-file', default=None)
    parser.add_argument('--evidence-dir', default=None)
    parser.add_argument('--evidence-tag', default=None)
    args = parser.parse_args()
    if args.evidence_dir and args.evidence_tag:
        parser.error('--evidence-dir and --evidence-tag are mutually exclusive')
    return args


def _env_bool(env: dict, name: str, default: bool = False) -> bool:
    value = env.get(name)
    if value is None or value == '':
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _bootstrap_sys_path(root: Path) -> None:
    for src_path in package_src_paths(root):
        src_str = str(src_path)
        if src_str not in sys.path:
            sys.path.insert(0, src_str)


def _resolve_evidence_dir(root: Path, args: argparse.Namespace) -> Optional[Path]:
    if args.evidence_tag:
        return root / 'var' / 'evidence' / args.evidence_tag
    if args.evidence_dir:
        path = Path(args.evidence_dir)
        if not path.is_absolute():
            path = root / path
        return path
    return None


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _write_log(handle, message: str) -> None:
    handle.write(message + '\n')
    handle.flush()


def _wait_for_dolphindb(env: dict) -> None:
    url = env.get('DI_EFFECT_IT_DOLPHINDB_URL')
    if not url:
        return
    if not _env_bool(env, 'DI_EFFECT_E2E_USE_DOLPHINDB', default=False):
        return
    if _env_bool(env, 'DI_EFFECT_E2E_SKIP_DOLPHINDB_WAIT', default=False):
        return

    retries_raw = env.get('DI_EFFECT_E2E_DOLPHINDB_RETRIES', '30')
    sleep_raw = env.get('DI_EFFECT_E2E_DOLPHINDB_SLEEP', '2')
    try:
        retries = int(retries_raw)
    except ValueError:
        retries = 30
    try:
        sleep_s = float(sleep_raw)
    except ValueError:
        sleep_s = 2.0

    try:
        from di_effect_db.dolphindb import create_dolphindb_session
    except Exception:
        print('DolphinDB client unavailable; skipping readiness wait.')
        return

    user = env.get('DI_EFFECT_IT_DOLPHINDB_USER')
    password = env.get('DI_EFFECT_IT_DOLPHINDB_PASSWORD')
    last_error = None
    for attempt in range(1, max(retries, 1) + 1):
        try:
            session = create_dolphindb_session(url, user=user, password=password)
            try:
                runner = getattr(session, 'run', None) or getattr(session, 'execute', None)
                if callable(runner):
                    runner('1+1')
            finally:
                closer = getattr(session, 'close', None)
                if callable(closer):
                    closer()
            if attempt > 1:
                print(f'DolphinDB ready after {attempt} attempts.')
            return
        except Exception as exc:
            last_error = exc
            time.sleep(sleep_s)

    raise RuntimeError(
        f'DolphinDB not ready after {retries} attempts. Last error: {last_error}'
    )


def main() -> int:
    args = parse_args()
    root = repo_root()
    _bootstrap_sys_path(root)
    env = apply_pythonpath()
    evidence_dir = _resolve_evidence_dir(root, args)
    log_handle = None
    summary_entries = []

    if args.include_e2e:
        env_file = resolve_env_file(root, args.env_file)
        if env_file:
            env.update(load_env_file(env_file))
        if env.get('DI_EFFECT_IT_DOLPHINDB_URL') and not env.get('DI_EFFECT_E2E_USE_DOLPHINDB'):
            env['DI_EFFECT_E2E_USE_DOLPHINDB'] = '1'
        _wait_for_dolphindb(env)

    if args.verbose_output:
        print(f'PYTHONPATH={env["PYTHONPATH"]}')
        if args.include_e2e:
            print('E2E env loaded from .env.integration.local/.example (override via --env-file).')
        if evidence_dir:
            print(f'Evidence log dir: {evidence_dir}')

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

    try:
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)
            log_handle = (evidence_dir / 'data-platform-examples.log').open('w', encoding='utf-8')
            _write_log(log_handle, f'started_at={_utc_now()}')
            _write_log(log_handle, f'include_e2e={args.include_e2e}')
            if args.env_file:
                _write_log(log_handle, f'env_file={args.env_file}')

        for path in examples:
            if not path.exists():
                raise FileNotFoundError(f'Example not found: {path}')
            print(f'Running {path}')
            started_at = _utc_now()
            exit_code = subprocess.run(
                [sys.executable, str(path)],
                check=False,
                env=env,
                cwd=str(root),
            ).returncode
            finished_at = _utc_now()
            if log_handle:
                _write_log(log_handle, f'run={path} start={started_at} end={finished_at} code={exit_code}')
            summary_entries.append(
                {
                    'path': str(path),
                    'started_at': started_at,
                    'finished_at': finished_at,
                    'exit_code': exit_code,
                }
            )
            if exit_code != 0:
                return exit_code
    finally:
        if evidence_dir:
            summary_path = evidence_dir / 'data-platform-examples.json'
            summary = {
                'started_at': summary_entries[0]['started_at'] if summary_entries else _utc_now(),
                'finished_at': _utc_now(),
                'include_e2e': args.include_e2e,
                'env_file': args.env_file,
                'runs': summary_entries,
            }
            summary_path.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        if log_handle:
            log_handle.close()

    print('Data platform examples completed successfully.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

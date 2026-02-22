"""Run Vale prose lint with baseline support."""

# ============================================================================
# Imports
# ============================================================================

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_CONFIG = Path('.config/lint/prose/vale/vale.ini')
DEFAULT_BASELINE = Path('.config/lint/prose/vale/vale-baseline.json')
DOC_EXTENSIONS = ('.md',)
EXCLUDE_PREFIXES = (
    '.git/',
    '.venv/',
    'venv/',
    'var/',
    'node_modules/',
    'dist/',
    'build/',
    '.tox/',
)

# ============================================================================
# Helpers
# ============================================================================


def _resolve_vale_bin() -> Optional[Path]:
    env_override = os.getenv('DI_EFFECT_VALE_BIN')
    if env_override:
        path = Path(env_override).expanduser()
        if path.exists():
            return path
    which_path = shutil.which('vale')
    if which_path:
        return Path(which_path)
    local_app = os.getenv('LOCALAPPDATA')
    if local_app:
        winget_link = Path(local_app) / 'Microsoft' / 'WinGet' / 'Links' / 'vale.exe'
        if winget_link.exists():
            return winget_link
    return None


def _normalize_path(path: Path, root: Path) -> Path:
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _should_include(path: Path, root: Path, include_ssot: bool) -> bool:
    rel = path.relative_to(root).as_posix()
    if not include_ssot and rel.startswith('docs/ssot/'):
        return False
    return not any(rel.startswith(prefix) for prefix in EXCLUDE_PREFIXES)


def _collect_targets(paths: Iterable[Path], root: Path, include_ssot: bool) -> List[Path]:
    targets: List[Path] = []
    for path in paths:
        resolved = _normalize_path(path, root)
        if resolved.is_dir():
            for file_path in resolved.rglob('*'):
                if not file_path.is_file():
                    continue
                if file_path.suffix.lower() not in DOC_EXTENSIONS:
                    continue
                if not _should_include(file_path, root, include_ssot):
                    continue
                targets.append(file_path)
        elif (
            resolved.is_file()
            and resolved.suffix.lower() in DOC_EXTENSIONS
            and _should_include(resolved, root, include_ssot)
        ):
            targets.append(resolved)
    return sorted({path.resolve() for path in targets})


def _chunk_targets(targets: List[Path], batch_size: int) -> Iterable[List[Path]]:
    for idx in range(0, len(targets), batch_size):
        yield targets[idx : idx + batch_size]


def _maybe_print_stderr(result: subprocess.CompletedProcess[str]) -> None:
    if result.returncode == 0:
        return
    stderr = result.stderr.strip()
    if stderr:
        print(stderr)


def _run_vale(
    vale_bin: Path,
    config_path: Path,
    targets: List[Path],
    root: Path,
) -> Tuple[int, List[Dict[str, object]]]:
    if not targets:
        return 0, []
    exit_code = 0
    alerts: List[Dict[str, object]] = []
    for batch in _chunk_targets(targets, batch_size=200):
        command = [
            str(vale_bin),
            '--output=JSON',
            '--config',
            str(config_path),
        ]
        command.extend(str(path) for path in batch)
        result = subprocess.run(
            command,
            cwd=str(root),
            check=False,
            capture_output=True,
            text=True,
        )
        exit_code = max(exit_code, result.returncode)
        stdout = result.stdout.strip()
        if not stdout:
            _maybe_print_stderr(result)
            continue
        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError:
            print(stdout)
            stderr = result.stderr.strip()
            if stderr:
                print(stderr)
            return 1, []
        alerts.extend(_normalize_alerts(payload, root))
    return exit_code, alerts


def _normalize_alerts(payload: Dict[str, object], root: Path) -> List[Dict[str, object]]:
    alerts: List[Dict[str, object]] = []
    for path, entries in payload.items():
        if not isinstance(entries, list):
            continue
        try:
            path_obj = Path(path)
        except TypeError:
            continue
        if path_obj.is_absolute():
            rel_path = path_obj.relative_to(root).as_posix()
        else:
            rel_path = path_obj.as_posix()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            alerts.append(
                {
                    'path': rel_path,
                    'line': entry.get('Line'),
                    'check': entry.get('Check'),
                    'message': entry.get('Message') or entry.get('Description'),
                }
            )
    alerts.sort(key=lambda item: (item['path'], item.get('line') or 0, item.get('check') or ''))
    return alerts


def _load_baseline(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding='utf-8'))
    alerts = data.get('alerts')
    if isinstance(alerts, list):
        return alerts
    return []


def _write_baseline(path: Path, alerts: List[Dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {'version': 1, 'alerts': alerts}
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def _diff_alerts(
    alerts: List[Dict[str, object]], baseline: List[Dict[str, object]]
) -> List[Dict[str, object]]:
    def _key(item: Dict[str, object]) -> Tuple[object, ...]:
        return (item.get('path'), item.get('line'), item.get('check'), item.get('message'))

    baseline_keys = {_key(item) for item in baseline}
    return [item for item in alerts if _key(item) not in baseline_keys]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    parser = argparse.ArgumentParser(description='Run Vale prose lint with baseline support.')
    parser.add_argument('paths', nargs='*', help='Files or directories to lint.')
    parser.add_argument('--config', default=str(DEFAULT_CONFIG), help='Path to vale.ini')
    parser.add_argument('--baseline', default=str(DEFAULT_BASELINE), help='Baseline JSON path')
    parser.add_argument('--refresh-baseline', action='store_true', help='Rewrite baseline')
    parser.add_argument('--include-ssot', action='store_true', help='Include docs/ssot files')
    args = parser.parse_args()

    root = repo_root()
    vale_bin = _resolve_vale_bin()
    if vale_bin is None:
        print('Vale CLI not found. Install via winget/brew or set DI_EFFECT_VALE_BIN.')
        return 1

    config_path = _normalize_path(Path(args.config), root)
    baseline_path = _normalize_path(Path(args.baseline), root)
    paths = [Path(path) for path in args.paths]
    if not paths:
        paths = [root / 'docs', root / 'rules']
    targets = _collect_targets(paths, root, args.include_ssot)
    if not targets:
        print('No documentation files found for Vale.')
        return 0

    _, alerts = _run_vale(vale_bin, config_path, targets, root)
    if args.refresh_baseline:
        _write_baseline(baseline_path, alerts)
        print(f'Vale baseline written to {baseline_path.as_posix()}')
        return 0

    if not baseline_path.exists():
        print('Vale baseline missing. Run with --refresh-baseline to generate it.')
        return 1

    baseline = _load_baseline(baseline_path)
    new_alerts = _diff_alerts(alerts, baseline)
    if not new_alerts:
        return 0

    print('Vale findings not in baseline:')
    for item in new_alerts:
        line = item.get('line') or 0
        check = item.get('check') or 'vale'
        message = item.get('message') or ''
        print(f'- {item.get("path")}:{line} {check}: {message}')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())

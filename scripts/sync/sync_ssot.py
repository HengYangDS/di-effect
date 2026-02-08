"""Sync SSOT design docs into this repo."""

import argparse
import os
import shutil
import sys
from pathlib import Path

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


from scripts._shared._script_utils import normalize_path  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Sync SSOT design documents.')
    parser.add_argument('--source-root', default=None)
    parser.add_argument('--destination-root', default=None)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--verbose-output', action='store_true')
    parser.add_argument('--clean', action='store_true')
    return parser.parse_args()


def count_files(path: Path) -> int:
    return sum(1 for item in path.rglob('*') if item.is_file())


def clean_destination(destination: Path) -> None:
    if not destination.exists():
        return
    for item in destination.iterdir():
        if item.name == 'NOTICE.md':
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()


def copy_tree(source: Path, destination: Path) -> None:
    for root, _, files in os.walk(source):
        root_path = Path(root)
        relative = root_path.relative_to(source)
        target_dir = destination / relative
        target_dir.mkdir(parents=True, exist_ok=True)
        for file_name in files:
            src = root_path / file_name
            dst = target_dir / file_name
            shutil.copy2(src, dst)


def main() -> int:
    args = parse_args()
    root = repo_root()
    source_root = Path(args.source_root) if args.source_root else root / '..' / 'quant-utils-base'
    destination_root = Path(args.destination_root) if args.destination_root else root / 'docs' / 'ssot'
    source_root = normalize_path(source_root, root).resolve()
    destination_root = normalize_path(destination_root, root)

    source_path = source_root / '.aiassistant' / 'design-analysis' / 'final'
    if not source_path.exists():
        raise FileNotFoundError(f'SSOT source not found: {source_path}')

    if args.verbose_output:
        top = [item.name for item in source_path.iterdir() if item.is_dir()]
        print(f'Top-level directories: {", ".join(top)}')

    if args.dry_run:
        source_count = count_files(source_path)
        print(f'SSOT dry run: {source_path} -> {destination_root}')
        print(f'Files: {source_count}')
        if not destination_root.exists():
            print('Destination directory will be created.')
        if args.clean:
            print('Clean: destination files (except NOTICE.md) will be removed.')
        print('No files copied.')
        return 0

    destination_root.mkdir(parents=True, exist_ok=True)
    if args.clean:
        clean_destination(destination_root)

    before = count_files(destination_root) if destination_root.exists() else 0
    copy_tree(source_path, destination_root)
    after = count_files(destination_root)
    print(f'SSOT sync complete: {source_path} -> {destination_root}')
    print(f'Files: before={before}, after={after}')

    rules_source = source_root / '.aiassistant' / 'rules' / 'guidelines.md'
    if rules_source.exists():
        rules_dest = root / 'rules'
        rules_dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rules_source, rules_dest / 'guidelines.md')
        print(f'Rules sync complete: {rules_source} -> {rules_dest}')

    return 0


if __name__ == '__main__':
    raise SystemExit(main())

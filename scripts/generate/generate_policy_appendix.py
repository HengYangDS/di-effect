"""Generate the policy appendix table from the registry."""

import argparse
import sys
from pathlib import Path
from typing import Mapping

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


from scripts._shared._script_utils import package_src_paths  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Generate policy appendix table.')
    parser.add_argument('--sync-upstream', action='store_true')
    parser.add_argument('--upstream-root', default=None)
    return parser.parse_args()


def _bootstrap_paths() -> None:
    root = repo_root()
    sys.path.insert(0, str(root))
    for src_path in package_src_paths(root):
        sys.path.insert(0, str(src_path))


def _format_value(value, *, quote_strings: bool) -> str:
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, str):
        return f"'{value}'" if quote_strings else value
    if isinstance(value, Mapping):
        items = []
        for key in sorted(value):
            items.append(f"'{key}': {_format_value(value[key], quote_strings=True)}")
        return '{' + ', '.join(items) + '}'
    if isinstance(value, (list, tuple)):
        items = [_format_value(item, quote_strings=True) for item in value]
        return '[' + ', '.join(items) + ']'
    return str(value)


def _format_example(value) -> str:
    if value is None:
        return ''
    return _format_value(value, quote_strings=False)


def _build_table(keys) -> str:
    lines = [
        '| Scope | Key | Type | Purpose | Example |',
        '| --- | --- | --- | --- | --- |',
    ]
    for entry in keys:
        scope = 'Pipeline' if entry.scope == 'pipeline' else 'Step'
        example = _format_example(entry.example)
        lines.append(
            f'| {scope} | `{entry.key}` | {entry.type} | {entry.purpose} | `{example}` |'
        )
    return '\n'.join(lines)


def _replace_section(content: str, table: str) -> str:
    begin = '<!-- REGISTRY:BEGIN -->'
    end = '<!-- REGISTRY:END -->'
    start = content.find(begin)
    if start == -1:
        raise ValueError('REGISTRY:BEGIN marker not found')
    finish = content.find(end)
    if finish == -1:
        raise ValueError('REGISTRY:END marker not found')
    before = content[:start]
    after = content[finish + len(end):]
    return f'{before}{begin}\n{table}\n{end}{after}'


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def _has_markers(content: str) -> bool:
    return '<!-- REGISTRY:BEGIN -->' in content and '<!-- REGISTRY:END -->' in content


def _update_target(path: Path, table: str) -> str:
    content = path.read_text(encoding='utf-8')
    if not _has_markers(content):
        raise ValueError(f'registry markers missing in {path}')
    updated = _replace_section(content, table)
    if updated != content:
        _write_text(path, updated)
        print(f'Updated policy appendix in {path}')
    else:
        print(f'Policy appendix already up to date in {path}')
    return updated


def main() -> int:
    args = parse_args()
    _bootstrap_paths()
    try:
        from di_effect_data.metadata import load_policy_registry
    except Exception as exc:
        print(f'ERROR: unable to import policy registry loader: {exc}', file=sys.stderr)
        return 1

    root = repo_root()
    guide_path = root / 'docs' / 'ssot' / 'guides' / 'data-platform' / '90_APPENDIX.md'
    if not guide_path.exists():
        print(
            f'ERROR: appendix not found at {guide_path}',
            file=sys.stderr,
        )
        return 1

    upstream_path = None
    if args.sync_upstream:
        upstream_root = Path(args.upstream_root) if args.upstream_root else (
            root.parent / 'quant-utils-base' / '.aiassistant' / 'design-analysis' / 'final'
        )
        upstream_path = upstream_root / 'guides' / 'data-platform' / '90_APPENDIX.md'
        if not upstream_path.exists():
            print(
                f'ERROR: upstream appendix not found at {upstream_path}',
                file=sys.stderr,
            )
            return 1
    try:
        registry = load_policy_registry()
    except Exception as exc:
        print(f'ERROR: failed to load policy registry: {exc}', file=sys.stderr)
        return 1

    table = _build_table(registry.keys.values())
    try:
        updated = _update_target(guide_path, table)
    except ValueError as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1

    if upstream_path is not None:
        try:
            _update_target(upstream_path, table)
        except ValueError as exc:
            print(f'ERROR: {exc}', file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

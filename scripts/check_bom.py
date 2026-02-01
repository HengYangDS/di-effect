"""Fail if UTF-8 BOM markers are present in source files."""

from pathlib import Path

from _script_utils import repo_root  # noqa: E402


def should_scan(path: Path) -> bool:
    return path.suffix.lower() in {'.py', '.md', '.toml'}


def main() -> int:
    root = repo_root()
    offenders = []
    for path in root.rglob('*'):
        if not path.is_file():
            continue
        if not should_scan(path):
            continue
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if data.startswith(b'\xef\xbb\xbf'):
            offenders.append(path.relative_to(root))

    if offenders:
        print('UTF-8 BOM markers detected:')
        for path in offenders:
            print(f'- {path}')
        return 1

    print('BOM check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

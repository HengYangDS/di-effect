"""Generate grouped optional requirement files."""

import argparse
import os
import subprocess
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


from scripts._shared._script_utils import repo_root  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Generate grouped optional requirements.')
    parser.add_argument('--check', action='store_true')
    return parser.parse_args()


def run(command: list, root: Path, env: dict) -> None:
    subprocess.run(command, check=True, cwd=str(root), env=env)


def main() -> int:
    args = parse_args()
    root = repo_root()
    env = dict(os.environ)
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    pydantic2_requirements = 'apache-airflow,langchain,openai,llama-index,mcp'
    base_excludes = f'{pydantic2_requirements},openlineage-client'
    base_command = [
        sys.executable,
        'scripts/generate/generate_optional_requirements.py',
        '--output',
        'requirements-optional-pydantic1.txt',
        '--exclude-requirements',
        base_excludes,
    ]
    ai_command = [
        sys.executable,
        'scripts/generate/generate_optional_requirements.py',
        '--output',
        'requirements-optional-pydantic2.txt',
        '--include-requirements',
        pydantic2_requirements,
    ]
    if args.check:
        base_command.append('--check')
        ai_command.append('--check')

    run(base_command, root, env)
    run(ai_command, root, env)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

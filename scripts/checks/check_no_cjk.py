from pathlib import Path
import re
import sys
from typing import List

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



ROOT = Path("docs/ssot")
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")


def resolve_root() -> Path:
    if ROOT.is_absolute():
        return ROOT
    repo_root = Path(__file__).resolve().parents[2]
    return (repo_root / ROOT).resolve()


def main() -> int:
    root = resolve_root()
    if not root.exists():
        print("docs/ssot dir not found.", file=sys.stderr)
        return 2

    errors: List[str] = []

    for path in sorted(root.rglob("*.md")):
        text = path.read_text(encoding="utf-8-sig")
        for idx, line in enumerate(text.splitlines(), 1):
            if CJK_RE.search(line):
                errors.append(f"{path}:{idx} contains CJK characters")

    if errors:
        for err in errors:
            print(f"- {err}")
        print("\nCJK check: FAIL")
        return 1

    print("CJK check: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

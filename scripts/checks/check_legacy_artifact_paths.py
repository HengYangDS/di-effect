"""Fail if legacy artifact paths appear in docs."""

from pathlib import Path

import sys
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



LEGACY_MARKERS = (
    "var/artifacts/evidence",
    "var/e2e-artifacts",
    "var/airflow-artifacts",
)


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    docs_root = root / "docs"
    if not docs_root.exists():
        print("docs/ directory not found.")
        return 0

    offenders = []
    for path in sorted(docs_root.rglob("*.md")):
        try:
            lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, 1):
            for marker in LEGACY_MARKERS:
                if marker in line:
                    rel = path.relative_to(root)
                    offenders.append(f"{rel}:{idx} contains legacy path '{marker}'")
                    break

    if offenders:
        print("Legacy artifact paths detected:")
        for item in offenders:
            print(f"- {item}")
        print("Use var/evidence and var/artifacts/e2e/* instead.")
        return 1

    print("Legacy artifact path check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

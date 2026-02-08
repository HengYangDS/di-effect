from datetime import datetime
from pathlib import Path
import re
import sys
from typing import List
from typing import Tuple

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

HISTORY_HEADING_RE = re.compile(
    r"^#{2,}\s+(?:\d+(?:\.\d+)?\.?\s+)?(version history|change log|changelog)\b",
    re.IGNORECASE,
)
UPDATES_HEADING_RE = re.compile(r"^#{2,}\s+recent updates\b", re.IGNORECASE)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VERSION_RE = re.compile(r"^\d+\.\d+$")


def is_code_fence(line: str) -> bool:
    return line.strip().startswith("```")


def find_table_header(lines: List[str], start_idx: int) -> Tuple[List[str], int]:
    idx = start_idx
    while idx < len(lines):
        if lines[idx].strip().startswith("|"):
            break
        if lines[idx].strip().startswith("## "):
            return [], idx
        idx += 1

    if idx >= len(lines) or not lines[idx].strip().startswith("|"):
        return [], idx

    header_cols = [col.strip() for col in lines[idx].strip().strip("|").split("|")]

    idx += 1
    if idx < len(lines) and re.match(r"^\|\s*-", lines[idx].strip()):
        idx += 1

    return header_cols, idx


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
        lines = text.splitlines()
        in_code = False
        idx = 0

        while idx < len(lines):
            line = lines[idx]
            if is_code_fence(line):
                in_code = not in_code
                idx += 1
                continue
            if in_code:
                idx += 1
                continue

            if HISTORY_HEADING_RE.match(line):
                heading = line.strip()
                header_cols, row_idx = find_table_header(lines, idx + 1)
                if not header_cols:
                    errors.append(f"{path}: {heading} table missing header row")
                    idx = row_idx
                    continue

                version_idx = None
                date_idx = None
                for col_idx, col in enumerate(header_cols):
                    lowered = col.lower()
                    if lowered == "version":
                        version_idx = col_idx
                    if lowered == "date":
                        date_idx = col_idx

                if version_idx is None or date_idx is None:
                    errors.append(f"{path}: {heading} table missing Version/Date columns")
                    idx = row_idx
                    continue

                dates: List[datetime] = []
                saw_row = False
                while row_idx < len(lines):
                    row = lines[row_idx].strip()
                    if not row.startswith("|"):
                        break
                    cols = [col.strip() for col in row.strip("|").split("|")]
                    if len(cols) <= max(version_idx, date_idx):
                        errors.append(f"{path}: {heading} row missing columns")
                        row_idx += 1
                        continue
                    version = cols[version_idx]
                    date = cols[date_idx]
                    if not VERSION_RE.match(version):
                        errors.append(f"{path}: {heading} invalid version '{version}'")
                    if date == "YYYY-MM-DD":
                        saw_row = True
                        row_idx += 1
                        continue
                    if not DATE_RE.match(date):
                        errors.append(f"{path}: {heading} invalid date '{date}'")
                    else:
                        dates.append(datetime.strptime(date, "%Y-%m-%d"))
                    saw_row = True
                    row_idx += 1

                if not saw_row:
                    errors.append(f"{path}: {heading} has no data rows")
                else:
                    for current, next_dt in zip(dates, dates[1:]):
                        if current < next_dt:
                            errors.append(
                                f"{path}: {heading} not in reverse chronological order"
                            )
                            break

                idx = row_idx
                continue

            if UPDATES_HEADING_RE.match(line):
                heading = line.strip()
                header_cols, row_idx = find_table_header(lines, idx + 1)
                if not header_cols:
                    errors.append(f"{path}: {heading} table missing header row")
                    idx = row_idx
                    continue

                date_idx = None
                for col_idx, col in enumerate(header_cols):
                    if col.lower() == "date":
                        date_idx = col_idx

                if date_idx is None:
                    errors.append(f"{path}: {heading} table missing Date column")
                    idx = row_idx
                    continue

                dates = []
                saw_row = False
                while row_idx < len(lines):
                    row = lines[row_idx].strip()
                    if not row.startswith("|"):
                        break
                    cols = [col.strip() for col in row.strip("|").split("|")]
                    if len(cols) <= date_idx:
                        errors.append(f"{path}: {heading} row missing columns")
                        row_idx += 1
                        continue
                    date = cols[date_idx]
                    if not DATE_RE.match(date):
                        errors.append(f"{path}: {heading} invalid date '{date}'")
                    else:
                        dates.append(datetime.strptime(date, "%Y-%m-%d"))
                    saw_row = True
                    row_idx += 1

                if not saw_row:
                    errors.append(f"{path}: {heading} has no data rows")
                else:
                    for current, next_dt in zip(dates, dates[1:]):
                        if current < next_dt:
                            errors.append(
                                f"{path}: {heading} not in reverse chronological order"
                            )
                            break

                idx = row_idx
                continue

            idx += 1

    if errors:
        for err in errors:
            print(f"- {err}")
        print("\nVersion history check: FAIL")
        return 1

    print("Version history check: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

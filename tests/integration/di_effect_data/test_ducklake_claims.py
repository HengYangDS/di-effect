"""Two-process acceptance of the claims table: two landings at once store each claim once.

They run only when a catalog and a data directory are named in the environment, as in
`test_ducklake_dataset.py`.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest

# The extra is optional; see `test_ducklake_conflict.py` for why the import is guarded this way.
try:
    import duckdb
except ImportError:  # pragma: no cover - the extra is optional
    duckdb = None

from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.lakehouse import claims as claims_module
from di_effect_data.io.storage.lakehouse.claims import append_claims
from di_effect_data.io.storage.lakehouse.claims import ensure_claims_table
from di_effect_data.io.storage.lakehouse.claims import read_claims
from tests.integration.di_effect_data.test_ducklake_checked_write import _await
from tests.unit.di_effect_data.contract.test_compare import DAY_END
from tests.unit.di_effect_data.contract.test_compare import DAY_START
from tests.unit.di_effect_data.contract.test_compare import _pair

# ============================================================================
# Test Data
# ============================================================================

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(duckdb is None, reason="install the duckdb extra to run"),
    pytest.mark.skipif(
        not (
            os.environ.get("DI_EFFECT_DUCKLAKE_CATALOG")
            and os.environ.get("DI_EFFECT_DUCKLAKE_DATA")
        ),
        reason="set DI_EFFECT_DUCKLAKE_CATALOG and DI_EFFECT_DUCKLAKE_DATA to run",
    ),
]

_COMPETITOR = """
import sys, time
from pathlib import Path
from tests.integration.di_effect_data.test_ducklake_claims import _connect, _pair, append_claims

table, gate = sys.argv[1], Path(sys.argv[2])
connection = _connect()
(gate / "ready").touch()
deadline = time.monotonic() + 60
while not (gate / "staged").exists():
    if time.monotonic() > deadline:
        sys.exit("TIMED-OUT waiting for the other landing")
    time.sleep(0.02)
assert append_claims(connection, table, _pair()).value == 4
(gate / "committed").touch()
"""

# ============================================================================
# Private Helpers
# ============================================================================


def _connect() -> object:
    return connect_ducklake(
        catalog=os.environ["DI_EFFECT_DUCKLAKE_CATALOG"],
        data_path=os.environ["DI_EFFECT_DUCKLAKE_DATA"],
    )


# ============================================================================
# Tests
# ============================================================================


def test_two_landings_at_once_store_each_claim_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    connection, table = _connect(), f"raw.claims_{uuid4().hex[:10]}"
    ensure_claims_table(connection, table)
    process = subprocess.Popen(
        [sys.executable, "-c", _COMPETITOR, table, str(tmp_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    append = claims_module.append_records

    def pausing(*arguments: object) -> None:
        append(*arguments)  # type: ignore[arg-type]
        # This landing has staged its rows; the other one commits the same claims before it does.
        (tmp_path / "staged").touch()
        _await(tmp_path / "committed", process)

    try:
        _await(tmp_path / "ready", process)
        monkeypatch.setattr(claims_module, "append_records", pausing)
        commit = append_claims(connection, table, _pair())
    finally:
        process.kill()
        process.communicate()

    assert (commit.value, commit.attempts) == (0, 2)
    stored = read_claims(connection, table, valid_from=DAY_START, valid_to=DAY_END)
    assert len(stored) == len(_pair())
    connection.close()  # type: ignore[attr-defined]

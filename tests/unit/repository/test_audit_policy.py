"""Tests for the pip-audit exception policy that the nox session `audit` applies."""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
import importlib
import tomllib
from typing import Any

import pytest

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

noxfile = importlib.import_module("noxfile")

POLICY = repository_root() / ".config" / "checks" / "pip-audit" / "policy.toml"
LOCK = repository_root() / "uv.lock"
REVIEW = dt.date(2026, 12, 15)
EXCEPTION = {
    "id": "PYSEC-2021-876",
    "package": "apache-dolphinscheduler",
    "reason": "the advisory names the server, not the SDK",
    "recorded": dt.date(2026, 11, 15),
    "review": REVIEW,
    "source": ["PYSEC-2021-876", "CVE-2020-13922"],
}
FINDING = noxfile.Finding(
    "apache-dolphinscheduler", frozenset({"PYSEC-2021-876", "CVE-2020-13922"}), frozenset()
)
UNPATCHED = {
    "id": "PYSEC-2026-4404",
    "package": "orjson",
    "scope": "orjson through the prefect extra",
    "reason": "a heap buffer overflow in dumps(); the locked release is affected and none is fixed",
    "recorded": dt.date(2026, 12, 11),
    "review": dt.date(2026, 12, 18),
    "clears": "a release that fixes it",
    "source": ["PYSEC-2026-4404", "CVE-2026-111186"],
}
UNPATCHED_FINDING = noxfile.Finding(
    "orjson", frozenset({"PYSEC-2026-4404", "CVE-2026-111186"}), frozenset()
)

# ============================================================================
# Tests
# ============================================================================


def test_exception_applies_to_a_finding_on_its_package() -> None:
    applied, failures = noxfile.judge_exceptions([EXCEPTION], [FINDING], REVIEW)

    assert applied == [EXCEPTION]
    assert failures == []


def test_exception_past_its_review_date_fails() -> None:
    tomorrow = REVIEW + dt.timedelta(days=1)

    applied, failures = noxfile.judge_exceptions([EXCEPTION], [FINDING], tomorrow)

    assert applied == [EXCEPTION]
    assert failures == [
        "exception PYSEC-2021-876 on apache-dolphinscheduler passed its review date 2026-12-15"
    ]


def test_exception_that_matches_no_finding_is_stale() -> None:
    unrelated = noxfile.Finding("distributed", frozenset({"PYSEC-2026-169"}), frozenset())

    applied, failures = noxfile.judge_exceptions([EXCEPTION], [unrelated], REVIEW)

    assert applied == []
    assert failures == [
        "exception PYSEC-2021-876 on apache-dolphinscheduler matches no finding: remove it"
    ]


def test_exception_does_not_cover_the_same_advisory_on_another_package() -> None:
    elsewhere = noxfile.Finding("another-package", frozenset({"PYSEC-2021-876"}), frozenset())

    applied, failures = noxfile.judge_exceptions([EXCEPTION], [FINDING, elsewhere], REVIEW)

    assert applied == [EXCEPTION]
    assert failures == [
        "exception PYSEC-2021-876 on apache-dolphinscheduler does not cover another-package"
    ]


def test_findings_carry_the_normalized_package_and_every_advisory_id() -> None:
    report = {
        "dependencies": [
            {"name": "attrs", "version": "26.1.0", "vulns": []},
            {"name": "unresolved", "skip_reason": "not on the index"},
            {
                "name": "Apache_DolphinScheduler",
                "version": "4.1.0",
                "vulns": [
                    {"id": "PYSEC-2021-876", "aliases": ["CVE-2020-13922"], "fix_versions": []}
                ],
            },
        ]
    }

    assert noxfile.audit_findings(report) == [FINDING]


RECORDS = {
    "exception": {"id", "package", "reason", "recorded", "review", "source"},
    "unpatched": {"id", "package", "scope", "reason", "recorded", "review", "clears", "source"},
}
STRINGS = {"id", "package", "scope", "reason", "clears"}


def _records(policy: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Return every record of the policy, each with the table that holds it."""
    return [(table, row) for table in RECORDS for row in policy.get(table, [])]


def test_repository_policy_rows_are_complete_and_dated() -> None:
    policy = tomllib.loads(POLICY.read_text(encoding="utf-8"))

    assert not set(policy) - set(RECORDS), f"undeclared tables in {POLICY.name}"
    records = _records(policy)
    assert records, f"{POLICY.name} records no advisory"
    for table, row in records:
        assert set(row) == RECORDS[table], table
        for field in RECORDS[table] & STRINGS:
            assert isinstance(row[field], str), f"{table} {field}"
            assert row[field].strip(), f"{table} {field}"
        assert isinstance(row["source"], list), f"{table} source"
        assert all(isinstance(entry, str) for entry in row["source"]), f"{table} source"
        assert row["id"] in row["source"]
        assert type(row["recorded"]) is dt.date
        assert type(row["review"]) is dt.date
        assert row["recorded"] < row["review"]


def test_every_recorded_package_is_one_the_lock_carries() -> None:
    policy = tomllib.loads(POLICY.read_text(encoding="utf-8"))
    locked = {
        noxfile._distribution(package["name"])
        for package in tomllib.loads(LOCK.read_text(encoding="utf-8"))["package"]
    }

    records = _records(policy)
    assert records, f"{POLICY.name} records no advisory"
    for table, row in records:
        assert noxfile._distribution(row["package"]) in locked, (
            f"{table} {row['id']} names {row['package']}, which {LOCK.name} does not carry"
        )


def test_an_unpatched_record_applies_only_while_it_matches() -> None:
    review = UNPATCHED["review"]
    applied, failures = noxfile.judge_unpatched([UNPATCHED], [UNPATCHED_FINDING], review)

    assert applied == [UNPATCHED]
    assert failures == []

    _, late = noxfile.judge_unpatched(
        [UNPATCHED], [UNPATCHED_FINDING], UNPATCHED["review"] + dt.timedelta(days=1)
    )
    assert late == ["unpatched PYSEC-2026-4404 on orjson passed its review date 2026-12-18"]

    _, absent = noxfile.judge_unpatched([UNPATCHED], [FINDING], UNPATCHED["review"])
    assert absent == ["unpatched PYSEC-2026-4404 on orjson matches no finding: remove it"]


def test_a_finding_a_release_fixes_is_never_recorded() -> None:
    fixed = noxfile.Finding("orjson", frozenset({"PYSEC-2026-4404"}), frozenset({"3.13.1"}))
    exception = {**EXCEPTION, "id": "PYSEC-2026-4404", "package": "orjson"}

    applied, failures = noxfile.judge_unpatched([UNPATCHED], [fixed], UNPATCHED["review"])
    _, excepted = noxfile.judge_exceptions([exception], [fixed], exception["review"])

    repair = "is fixed by ['3.13.1']: repair the lock"
    assert applied == []
    assert failures == [f"unpatched PYSEC-2026-4404 on orjson {repair}, remove the record"]
    assert excepted == [f"exception PYSEC-2026-4404 on orjson {repair}, remove the exception"]


def test_a_report_without_fix_versions_is_refused() -> None:
    report = {"dependencies": [{"name": "orjson", "vulns": [{"id": "PYSEC-2026-4404"}]}]}

    with pytest.raises(KeyError, match="fix_versions"):
        noxfile.audit_findings(report)


def test_an_unpatched_record_covers_one_finding_on_its_own_package() -> None:
    review = UNPATCHED["review"]
    elsewhere = noxfile.Finding("ujson", frozenset({"PYSEC-2026-4404"}), frozenset())
    twin = noxfile.Finding("orjson", frozenset({"PYSEC-2026-4404", "PYSEC-2026-9999"}), frozenset())

    _, other = noxfile.judge_unpatched([UNPATCHED], [UNPATCHED_FINDING, elsewhere], review)
    _, two = noxfile.judge_unpatched([UNPATCHED], [UNPATCHED_FINDING, twin], review)

    assert other == ["unpatched PYSEC-2026-4404 on orjson does not cover ujson"]
    assert two == [
        "unpatched PYSEC-2026-4404 on orjson matches 2 findings: record each by its own id"
    ]


def test_the_session_hides_every_recorded_id_and_refuses_a_fixed_one() -> None:
    policy = {"exception": [EXCEPTION], "unpatched": [UNPATCHED]}
    fixed = noxfile.Finding("orjson", frozenset({"PYSEC-2026-4404"}), frozenset({"3.13.1"}))

    lines, failures = noxfile.judge_policy(policy, [FINDING, UNPATCHED_FINDING], REVIEW)
    _, refused = noxfile.judge_policy(policy, [FINDING, fixed], REVIEW)

    assert noxfile.recorded_ids(policy) == ["PYSEC-2021-876", "PYSEC-2026-4404"]
    assert [line.split(":")[0] for line in lines] == [
        "exception applied",
        "unpatched advisory recorded",
    ]
    assert failures == []
    repair = "is fixed by ['3.13.1']: repair the lock, remove the record"
    assert refused == [f"unpatched PYSEC-2026-4404 on orjson {repair}"]

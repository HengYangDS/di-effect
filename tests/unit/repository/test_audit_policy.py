"""Tests for the pip-audit exception policy that the nox session `audit` applies."""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
import importlib
import tomllib

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

noxfile = importlib.import_module("noxfile")

POLICY = repository_root() / ".config" / "checks" / "pip-audit" / "policy.toml"
REVIEW = dt.date(2026, 12, 15)
EXCEPTION = {
    "id": "PYSEC-2021-876",
    "package": "apache-dolphinscheduler",
    "reason": "the advisory names the server, not the SDK",
    "recorded": dt.date(2026, 11, 15),
    "review": REVIEW,
    "source": ["PYSEC-2021-876", "CVE-2020-13922"],
}
FINDING = ("apache-dolphinscheduler", frozenset({"PYSEC-2021-876", "CVE-2020-13922"}))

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
    unrelated = ("distributed", frozenset({"PYSEC-2026-169"}))

    applied, failures = noxfile.judge_exceptions([EXCEPTION], [unrelated], REVIEW)

    assert applied == []
    assert failures == [
        "exception PYSEC-2021-876 on apache-dolphinscheduler matches no finding: remove it"
    ]


def test_exception_does_not_cover_the_same_advisory_on_another_package() -> None:
    elsewhere = ("another-package", frozenset({"PYSEC-2021-876"}))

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
                "vulns": [{"id": "PYSEC-2021-876", "aliases": ["CVE-2020-13922"]}],
            },
        ]
    }

    assert noxfile.audit_findings(report) == [FINDING]


def test_repository_policy_rows_are_complete_and_dated() -> None:
    exceptions = tomllib.loads(POLICY.read_text(encoding="utf-8"))["exception"]

    assert exceptions
    for exception in exceptions:
        assert set(exception) == {"id", "package", "reason", "recorded", "review", "source"}
        assert exception["id"] in exception["source"]
        assert exception["reason"].strip()
        assert type(exception["recorded"]) is dt.date
        assert type(exception["review"]) is dt.date
        assert exception["recorded"] < exception["review"]

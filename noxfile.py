"""Nox sessions of the repository: the checks that need an interpreter matrix or a report.

Every session runs one native command in the locked uv environment and writes its reports under
the ignored ``build/runtime/work/nox/<session>/`` directory, or under the path a gate passes in
``ETHOS_NATIVE_OUTPUT_DIR``. Formatting is not a session here: ETHOS runs the formatters.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import parse as parse_xml

import nox

TOOLCHAIN = Path(".config/mise/config.toml")
# The interpreters that the toolchain declares, as `<major>.<minor>`: the `tests` sessions run
# on each, the other sessions on the first.
PYTHONS = tuple(
    ".".join(version.split(".")[:2])
    for version in nox.project.load_toml(TOOLCHAIN)["tools"]["python"]
)
PACKAGES = sorted(path.parent for path in Path("packages").glob("*/pyproject.toml"))
PYTEST = (".config/checks/pytest/pytest.toml", "--rootdir=.")
SERVICE_TESTS = ("tests/services/connectors", "tests/services/e2e", "tests/services/telemetry")
# The modules that run only when a DuckLake catalog and a data directory are named. The proof's
# `ducklake` session names both, so this is the whole scope of the acceptance it proves.
DUCKLAKE_TESTS = (
    "tests/integration/di_effect_data/test_ducklake_checked_write.py",
    "tests/integration/di_effect_data/test_ducklake_claims.py",
    "tests/integration/di_effect_data/test_ducklake_conflict.py",
    "tests/integration/di_effect_data/test_ducklake_dataset.py",
    "tests/integration/di_effect_data/test_ducklake_lakehouse.py",
    "tests/integration/di_effect_data/test_ducklake_verdicts.py",
    "tests/integration/examples/test_daily_compare_job.py",
    "tests/integration/examples/test_research_factor_job.py",
)
COVERAGE = ".config/checks/coverage/coverage.toml"
DEPTRY = Path(".config/checks/deptry/policy.toml")
RUFF = ".config/checks/ruff/ruff.toml"
TY = ".config/checks/ty/ty.toml"
IMPORT_LINTER = ".config/checks/import-linter/import-linter.toml"
PIP_AUDIT = ("pip-audit", "--disable-pip", "--no-deps", "--progress-spinner", "off")
PIP_AUDIT_POLICY = Path(".config/checks/pip-audit/policy.toml")
# One export of the whole workspace, every group and extra, covers every locked requirement.
AUDITED_ENVIRONMENTS = {
    "workspace": ("--all-packages", "--all-groups", "--all-extras"),
}

nox.options.default_venv_backend = "uv"
nox.options.envdir = "build/runtime/tool-cache/nox"
nox.options.error_on_missing_interpreters = True
nox.options.sessions = ["tests", "coverage", "imports"]


def _root() -> Path:
    """Return the report root: the path a gate passes in, or the ignored default."""
    return Path(os.environ.get("ETHOS_NATIVE_OUTPUT_DIR", "build/runtime/work/nox"))


def _reports(session: nox.Session) -> Path:
    """Return the report directory of one session under the report root, created."""
    reports = _root() / session.name
    reports.mkdir(parents=True, exist_ok=True)
    return reports


def _sync(session: nox.Session, *groups: str) -> None:
    """Install the locked workspace and the named groups into the session's environment."""
    session.run_install(
        "uv",
        "sync",
        "--locked",
        "--all-packages",
        *(flag for group in groups for flag in ("--group", group)),
        env={"UV_PROJECT_ENVIRONMENT": session.virtualenv.location},
    )


def _sql_text(value: str | Path) -> str:
    """Return a value as a quoted SQL string literal."""
    return "'" + str(value).replace("'", "''") + "'"


def _create_ducklake_catalog(session: nox.Session, lake: Path) -> None:
    """Create the acceptance catalog in the mode that lets a commit run beside an open transaction.

    A rollback-journal SQLite catalog refuses a commit while another transaction is open, so the
    ordered conflict tests could not commit after a peer. DuckLake names ``META_JOURNAL_MODE
    'WAL'`` as the mode that allows an open transaction and a commit at the same time.
    """
    statement = (
        f"ATTACH {_sql_text('ducklake:sqlite:' + str(lake / 'catalog.sqlite'))} AS lake"
        f" (DATA_PATH {_sql_text(lake / 'data')}, META_JOURNAL_MODE 'WAL')"
    )
    session.run(
        "python",
        "-c",
        "\n".join(
            (
                "import duckdb",
                "connection = duckdb.connect()",
                "connection.execute('INSTALL ducklake; LOAD ducklake;')",
                f"connection.execute({statement!r})",
                "connection.close()",
            )
        ),
    )


@nox.session(python=PYTHONS)
def tests(session: nox.Session) -> None:
    """Run the test tree on one interpreter with JUnit and Cobertura branch coverage reports."""
    _sync(session, "test")
    reports = _reports(session)
    session.run(
        "python",
        "-B",
        "-m",
        "pytest",
        "-c",
        *PYTEST,
        f"--junitxml={reports / 'junit.xml'}",
        f"--basetemp={reports / 'tmp'}",
        "--cov",
        f"--cov-config={COVERAGE}",
        "--cov-branch",
        f"--cov-report=xml:{reports / 'coverage.xml'}",
        *session.posargs,
        env={"COVERAGE_FILE": str(reports / ".coverage")},
    )


@nox.session(python=PYTHONS[0])
def coverage(session: nox.Session) -> None:
    """Combine the interpreters' coverage data and report against the carrier's floor."""
    _sync(session, "test")
    reports = _reports(session)
    data = sorted(_root().glob("tests-*/.coverage*"))
    if not data:
        session.error("no coverage data: run the tests session first")
    combined = reports / ".coverage"
    env = {"COVERAGE_FILE": str(combined)}
    session.run("coverage", "combine", "--keep", f"--rcfile={COVERAGE}", *map(str, data), env=env)
    session.run(
        "coverage", "xml", f"--rcfile={COVERAGE}", "-o", str(reports / "coverage.xml"), env=env
    )
    session.run("coverage", "report", f"--rcfile={COVERAGE}", env=env)


@nox.session(python=PYTHONS[0])
def services(session: nox.Session) -> None:
    """Run the service tests against the Compose stacks they start; needs a Docker daemon.

    Paths given after ``--`` replace the default ones (``-- tests/services/heavy``). The tests
    run in one process, because a stack is a session fixture. The per-test timeout covers the
    test body only, so that a stack's start, with an image pull in it, is not cut off.
    """
    _sync(session, "test", "services")
    reports = _reports(session)
    session.run(
        "python",
        "-B",
        "-m",
        "pytest",
        "-c",
        *PYTEST,
        "-p",
        "no:xdist",
        "-o",
        "timeout_func_only=true",
        f"--junitxml={reports / 'junit.xml'}",
        f"--basetemp={reports / 'tmp'}",
        *(session.posargs or SERVICE_TESTS),
        # The suite deselects every test under a directory named `e2e` without this.
        env={"DI_EFFECT_IT_REAL": "1"},
    )


@nox.session(python=PYTHONS[0])
def ducklake(session: nox.Session) -> None:
    """Run the DuckLake acceptance against a SQLite catalog this session creates.

    Paths given after ``--`` replace the modules of ``DUCKLAKE_TESTS``; an option such as
    ``-k conflict`` is kept beside them. A DuckDB-file catalog holds an exclusive lock, so a
    second process cannot attach it; the SQLite catalog lets two writers in at once, and is
    created in WAL mode so a commit can run while another transaction is open, which the ordered
    conflict tests need. The catalog and the data directory are fresh on each run, and the session
    fails when the run skipped a test or ran none of the modules, because a run in which every test
    skips still exits zero.
    """
    _sync(session, "test", "ducklake")
    reports = _reports(session)
    lake = reports / "lake"
    shutil.rmtree(lake, ignore_errors=True)
    (lake / "data").mkdir(parents=True)
    _create_ducklake_catalog(session, lake)
    options = tuple(argument for argument in session.posargs if argument.startswith("-"))
    paths = tuple(argument for argument in session.posargs if not argument.startswith("-"))
    targets = paths or DUCKLAKE_TESTS
    report = reports / "junit.xml"
    session.run(
        "python",
        "-B",
        "-m",
        "pytest",
        "-c",
        *PYTEST,
        "-p",
        "no:xdist",
        *options,
        f"--junitxml={report}",
        f"--basetemp={reports / 'tmp'}",
        *targets,
        env={
            "DI_EFFECT_DUCKLAKE_CATALOG": f"ducklake:sqlite:{lake / 'catalog.sqlite'}",
            "DI_EFFECT_DUCKLAKE_DATA": str(lake / "data"),
        },
    )
    _require_executed(session, report, targets)


def _require_executed(session: nox.Session, report: Path, targets: tuple[str, ...]) -> None:
    """Fail unless the run executed a test of each target and skipped none.

    pytest exits zero when every test skips, so a session that named the wrong variable or ran in
    an environment without the extras would otherwise report a passing acceptance that ran none.
    """
    # The report was written by this session's own pytest run in the same call, not by a stranger.
    cases = list(parse_xml(report).getroot().iter("testcase"))  # noqa: S314 - own report
    skipped = [case.get("name") or "?" for case in cases if case.find("skipped") is not None]
    modules = {case.get("classname") or "" for case in cases}
    missing = [
        target for target in targets if target.removesuffix(".py").replace("/", ".") not in modules
    ]
    if skipped or missing:
        session.error(
            "the DuckLake acceptance must run every test it collects: "
            f"skipped={skipped} modules that ran no test={missing}"
        )


@nox.session(python=PYTHONS[0])
def types(session: nox.Session) -> None:
    """Type-check every package source tree with ty; findings are reported, not suppressed."""
    _sync(session, "check")
    session.run(
        "ty",
        "check",
        "--config-file",
        TY,
        "--output-format",
        "concise",
        *(str(package / "src") for package in PACKAGES),
    )


@nox.session(python=PYTHONS[0])
def deps(session: nox.Session) -> None:
    """Audit each package's declared dependencies against its imports with deptry."""
    _sync(session, "check")
    policy = nox.project.load_toml(DEPTRY)["deptry"]
    options = [
        "--ignore",
        ",".join(policy["ignore"]),
        "--known-first-party",
        ",".join(policy["known_first_party"]),
        "--package-module-name-map",
        ",".join(policy["package_module_name_map"]),
    ]
    for package in PACKAGES:
        session.run(
            "deptry", str(package / "src"), "--config", str(package / "pyproject.toml"), *options
        )


def _distribution(name: str) -> str:
    """Return a distribution name in its normalized form."""
    return re.sub(r"[-_.]+", "-", name).lower()


@dataclasses.dataclass(frozen=True)
class Finding:
    """One pip-audit finding: its package, its advisory ids and the releases that fix it."""

    package: str
    ids: frozenset[str]
    fixes: frozenset[str]


def audit_findings(report: dict[str, Any]) -> list[Finding]:
    """Return each finding of a pip-audit JSON report."""
    return [
        Finding(
            _distribution(dependency["name"]),
            frozenset((vuln["id"], *vuln.get("aliases", ()))),
            frozenset(vuln["fix_versions"]),
        )
        for dependency in report["dependencies"]
        for vuln in dependency.get("vulns", ())
    ]


def judge_exceptions(
    exceptions: list[dict[str, Any]],
    findings: list[Finding],
    today: dt.date,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return the exceptions that apply to the findings and every reason the policy fails.

    An exception applies when a finding on its package carries its id. The policy fails on an
    exception whose review date has passed, on one that matches no finding (stale), on a finding
    that carries an excepted id on a package the exception does not name, and on an excepted id
    that a release fixes, which the lock repairs instead.
    """
    applied, failures = [], []
    for exception in exceptions:
        label = f"exception {exception['id']} on {exception['package']}"
        package = _distribution(exception["package"])
        affected = {finding.package for finding in findings if exception["id"] in finding.ids}
        fixed = [
            finding.fixes
            for finding in findings
            if finding.package == package and exception["id"] in finding.ids and finding.fixes
        ]
        if package in affected and not fixed:
            applied.append(exception)
        if package not in affected:
            failures.append(f"{label} matches no finding: remove it")
        failures.extend(f"{label} does not cover {other}" for other in sorted(affected - {package}))
        if exception["review"] < today:
            failures.append(f"{label} passed its review date {exception['review']}")
        failures.extend(
            f"{label} is fixed by {sorted(fixes)}: repair the lock, remove the exception"
            for fixes in fixed
        )
    return applied, failures


def judge_unpatched(
    unpatched: list[dict[str, Any]],
    findings: list[Finding],
    today: dt.date,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return the unpatched records that apply and every reason the policy fails.

    A record names one advisory id on one package, as an exception does, and applies while a
    finding on that package carries the id and no release fixes it. The policy fails on a record
    that matches no finding or more than one on its package, on one whose advisory a release
    fixes, on one whose advisory another package also carries, and on one whose review date has
    passed.
    """
    applied, failures = [], []
    for record in unpatched:
        label = f"unpatched {record['id']} on {record['package']}"
        package = _distribution(record["package"])
        matched = [f for f in findings if record["id"] in f.ids]
        own = [f for f in matched if f.package == package]
        problems = [f"{label} does not cover {f.package}" for f in matched if f.package != package]
        if not own:
            problems.append(f"{label} matches no finding: remove it")
        if len(own) > 1:
            problems.append(f"{label} matches {len(own)} findings: record each by its own id")
        problems += [
            f"{label} is fixed by {sorted(f.fixes)}: repair the lock, remove the record"
            for f in own
            if f.fixes
        ]
        if record["review"] < today:
            problems.append(f"{label} passed its review date {record['review']}")
        if len(own) == 1 and not own[0].fixes:
            applied.append(record)
        failures += problems
    return applied, failures


def recorded_ids(policy: dict[str, Any]) -> list[str]:
    """Return every advisory id the policy records, in both tables, for `--ignore-vuln`."""
    return [row["id"] for table in ("exception", "unpatched") for row in policy.get(table, [])]


def judge_policy(
    policy: dict[str, Any], findings: list[Finding], today: dt.date
) -> tuple[list[str], list[str]]:
    """Return the line the session reports for each applied record, and every failure.

    The session hides every recorded id from pip-audit's own verdict, so these failures are the
    only place a recorded finding that a release fixes, or a stale or expired record, is refused.
    """
    exceptions, unpatched = policy.get("exception", []), policy.get("unpatched", [])
    applied, exception_failures = judge_exceptions(exceptions, findings, today)
    kept, unpatched_failures = judge_unpatched(unpatched, findings, today)
    lines = [
        f"exception applied: {row['id']} on {row['package']}"
        f" (recorded {row['recorded']}, review by {row['review']}): {row['reason']}"
        for row in applied
    ] + [
        f"unpatched advisory recorded: {row['id']} on {row['package']}"
        f" (scope {row['scope']}, recorded {row['recorded']}, review by {row['review']}):"
        f" {row['reason']}"
        for row in kept
    ]
    return lines, exception_failures + unpatched_failures


@nox.session(python=PYTHONS[0])
def audit(session: nox.Session) -> None:
    """Check every locked requirement against the PyPI advisory database with pip-audit.

    pip-audit reports only how many advisories `--ignore-vuln` hid, so each environment is
    audited twice: once without exceptions for the findings the policy is judged against, and
    once with every excepted id for pip-audit's own verdict.
    """
    _sync(session, "check")
    reports = _reports(session)
    policy = nox.project.load_toml(PIP_AUDIT_POLICY)
    ignored = [flag for advisory in recorded_ids(policy) for flag in ("--ignore-vuln", advisory)]
    findings, failures = [], []
    for name, selection in AUDITED_ENVIRONMENTS.items():
        requirements = str(reports / f"{name}.txt")
        export = ("uv", "export", "--quiet", "--frozen", "--no-emit-workspace", "-o", requirements)
        session.run(*export, *selection)
        pip_audit = (*PIP_AUDIT, "--requirement", requirements)
        found = reports / f"{name}.findings.json"
        found.unlink(missing_ok=True)
        as_json = ("--format", "json", "--output", str(found))
        session.run(*pip_audit, *as_json, success_codes=(0, 1), silent=True)
        if not found.is_file():
            session.error(f"unreadable audit of {name}")
        findings += audit_findings(json.loads(found.read_text(encoding="utf-8")))
        report = session.run(*pip_audit, *ignored, success_codes=(0, 1), silent=True)
        (reports / f"{name}.report.txt").write_text(report, encoding="utf-8")
        session.log(report)
        if "No known vulnerabilities found" not in report:
            failures.append(f"known vulnerabilities or an unreadable audit in {name}")
    today = dt.datetime.now(tz=dt.UTC).date()
    lines, judged = judge_policy(policy, findings, today)
    applied_report = "".join(f"{line}\n" for line in lines)
    (reports / "exceptions.report.txt").write_text(applied_report, encoding="utf-8")
    for line in lines:
        session.warn(line)
    failures += judged
    if failures:
        session.error("; ".join(failures))


@nox.session(python=PYTHONS[0])
def imports(session: nox.Session) -> None:
    """Check the package layering and the ban on removed distributions with import-linter."""
    _sync(session, "check")
    session.run("lint-imports", "--config", IMPORT_LINTER, "--no-cache")


@nox.session(python=PYTHONS[0])
def lint(session: nox.Session) -> None:
    """Report Ruff lint findings and unformatted files without changing anything."""
    _sync(session, "check")
    session.run("ruff", "check", "--no-cache", "--config", RUFF, ".")
    session.run("ruff", "format", "--check", "--config", RUFF, ".")


@nox.session(python=PYTHONS[0])
def fix(session: nox.Session) -> None:
    """Apply Ruff's safe fixes and formatting."""
    _sync(session, "check")
    session.run("ruff", "check", "--fix", "--config", RUFF, ".")
    session.run("ruff", "format", "--config", RUFF, ".")

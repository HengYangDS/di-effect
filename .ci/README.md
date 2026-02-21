# CI/CD Templates

This directory contains platform-agnostic CI templates. Copy and customize the
file that matches your hosting platform.

______________________________________________________________________

## Templates

- github-actions.yml.template
- gitlab-ci.yml.template
- makefile-ci.sh.template
- renovate.json.template

______________________________________________________________________

## Core Commands

These templates rely on repo tooling (see `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`):

- RUN-01 (policy gates)
- RUN-10 (tests)
- RUN-13 (matrix tests)

______________________________________________________________________

## Notes

- Template runs on every push; narrow the push filter if you only want the default branch.
- Install requirements from requirements-dev.txt (and optionally
  requirements-optional-pydantic1.txt or requirements-optional-pydantic2.txt);
  all are generated from pyproject (not SSOT).
- Adjust Python version matrix to your support policy.
- Legacy matrix jobs (py36/py37) run a fast test pass to enforce minimum compatibility.
- Policy job runs the IDE sync check (SSOT-29) against `.config/ide/pycharm`.

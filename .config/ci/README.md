# CI/CD Templates

Platform-agnostic CI templates for policy, tests, and compatibility gates. Copy and customize the
file that matches your hosting platform.

## Templates

- github-actions.yml.template
- gitlab-ci.yml.template
- makefile-ci.sh.template
- renovate.json.template

---

## Core Commands

These templates rely on repo tooling (see `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`):

- RUN-01 (policy gates)
- RUN-10 (tests)
- RUN-13 (matrix tests)

---

## Usage Notes

- Templates run on every push; narrow the push filter if you only want the default branch.
- Install requirements from .config/requirements/requirements-dev.txt (and optionally
  .config/requirements/requirements-optional-pydantic1.txt or
  .config/requirements/requirements-optional-pydantic2.txt); all are generated from pyproject (not
  SSOT).
- Adjust the Python version matrix to your support policy.
- Matrix jobs (py36-py313) run a fast test pass to enforce compatibility.
- Policy job runs the IDE sync check (SSOT-29) against `.config/ide/pycharm`.

# Design: CI Mermaid Browser Bootstrap Resource Guard

## Root Cause

The hosted GitLab template decided Mermaid browser proof inside inline YAML and installed full
`chromium` directly through `apt-get`. When the diff base is absent in a shallow checkout, the
bootstrap intentionally falls back to browser-backed proof. That is semantically correct, but the
resource behavior was too heavy for the Linux/arm64 runner: installing full Chromium pulled desktop
dependencies and the process was killed before the repository gate ran.

## Approach

Move the bootstrap into `.config/ci/scripts/install_mermaid_browser.sh` and make it the single
script called by the hosted GitLab template and generated `.gitlab-ci.yml`.

The script keeps the existing proof-selection semantics:

- derive `fast`, `full`, or `scheduled` mode from the CI policy variables;
- resolve the merge-request or push diff base;
- attempt a bounded shallow fetch when the base commit is missing from the CI checkout;
- skip browser bootstrap for unrelated fast diffs;
- install a browser fail-closed for full/scheduled proof, unavailable diff, CI/Mermaid runtime
  changes, or changed Markdown with Mermaid fences.

The resource guard changes only the installation strategy:

- prefer existing browser binaries already on `PATH`;
- prefer `chromium-headless-shell` before full `chromium`;
- make the package list configurable with `DI_EFFECT_MERMAID_BROWSER_APT_PACKAGES`;
- wrap `apt-get update/install` in the same retry pattern used by other hosted package bootstraps.

## Evidence

The change is guarded by static tests over both hosted GitLab surfaces and the new installer script,
CI template sync checks, OpenSpec validation, changed-scope docs checks, and the hosted GitLab
`dev/master` pipelines after closeout.

# Proposal: CI Python Install Timeout Resilience

## Summary

Make CI Python dependency bootstrap resilient to slow mirrored uv wheel downloads by giving the
shared installer a bounded, runner-overridable uv HTTP timeout.

---

## Problem

Hosted GitLab jobs can spend their proof budget in Python dependency bootstrap when a selected
package mirror is slow. The CI installer already retries pip and uv installs, but uv requests still
use the default short HTTP timeout, so a single slow wheel download can fail repeatedly before the
installer-level retry has a useful chance to complete.

---

## Scope

- Give the repository-owned Python dependency installer a bounded default uv HTTP timeout.
- Keep the timeout overridable through CI environment variables.
- Document the timeout alongside the existing retry and index-selection contracts.
- Cover the installer contract with the existing CI bootstrap unit tests.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ci-python-install-timeout; reuse=extend; change=hosted and
  emulator Python dependency install lanes use the shared installer with a bounded, overridable uv
  HTTP timeout so slow package-mirror downloads fail at the installer retry boundary instead of the
  default short uv request timeout; facet:lifecycle=implementation,validation;
  facet:surface=cli,docs; facet:authority=repo-local; facet:support_status=current-lts.

---

## Non-Goals

- Changing dependency versions or lock contents.
- Replacing the selected package mirror.
- Adding another CI install wrapper.

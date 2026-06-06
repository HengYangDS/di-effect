# Proposal: dependency-latest-stable-sweep-20260606

## Summary

Refresh the repository's Python 3.12+ dependency and tool surfaces to the latest stable versions
that remain compatible with active optional profiles, generated locks, and local tool stacks.

---

## Problem

The repo-wide version sweep left a small set of direct pins and generated locks behind the current
stable package registry state. Some surfaces also mirror package versions outside requirements
files, including the optional dependency catalog, Prefect compose image tags, and the LikeC4 npm
tool lock.

The update must distinguish safe latest-stable bumps from ecosystem compatibility ceilings. In
particular, governance and data-quality optional profiles still require bounded compatibility for
`packaging` and `dask`.

---

## Scope

- Raise latest-stable Python dev and optional dependency versions where the Python 3.12+ resolver
  accepts them.
- Regenerate dev and optional requirements projections and lock files with upgrade resolution.
- Sync optional package catalog entries and local Prefect stack image tags with upgraded versions.
- Update LikeC4 npm tooling and lock data.
- Keep documented compatibility ceilings where the latest stable ecosystem package still requires
  them.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=dependency-latest-stable-sweep-20260606; reuse=extend; change=Python
  3.12+ direct dependencies, generated requirements and lock projections, local tool locks, optional
  catalog package facts, and runtime image mirrors stay aligned with latest stable compatible
  releases or carry explicit compatibility ceilings; facet:lifecycle=implementation,validation;
  facet:surface=cli,docs; facet:authority=repo-local; facet:support_status=current-lts.

---

## Non-Goals

- Enabling pre-release dependency versions.
- Dropping the Python 3.12 runtime floor or the current Python 3.14 validation ceiling.
- Removing compatibility ceilings required by latest stable `acryl-datahub` or
  `soda-core-pandas-dask`.

# Design

## Context

See `proposal.md` for why and the spec delta for the obligation. mise documents its template
variable `tools`: while one installed version of a tool is active, `tools.<tool>.path` names its
install path; while several are, `tools.<tool>` is a list and `tools.<tool>[0].path` names the
first. A declared version that is not installed is left out, and `mise install --locked` runs
before the task. The toolchain declares `python = ["3.14.10"]`, one version in list syntax, and
mise treats it as one version: `{{tools.python[0].path}}` does not render (mise reports that the
field `path` is not defined), and `{{tools.python.path}}` renders the install path of Python
3.14.10. `noxfile.py` and the interpreter
tests read the list; the `bootstrap` task is the only template that names the interpreter.

## Goals / Non-Goals

**Goals:**

- `mise run bootstrap` creates the environment on the one declared interpreter, locally and in both
  CI pipelines.
- A change to the number of interpreters that leaves the task's form behind fails a unit test
  before it reaches a pipeline.

**Non-Goals:**

- A template that renders for one interpreter and for several. While there is one, the branch for
  several would serve only a future need; a second interpreter changes the task, the matrix gate
  (Change `python-range-314`, decision 9) and this test together.
- Running the environment setup inside the full proof.

## Decisions

### D1 — Name the interpreter in mise's form for one version

The task keeps an explicit interpreter path, now `{{tools.python.path}}`. Dropping `--python`, or
passing a version such as `3.14`, would let uv choose among the interpreters it finds, which may
include one it manages itself rather than the pinned 3.14.10. The list syntax stays: `noxfile.py`
reads the interpreters from it, and mise treats a one-entry list as one version.

### D2 — A test derives the form from the declared interpreters

The interpreter tests already read the declared interpreters through `noxfile.PYTHONS`. The new
test derives the expected form from how many there are and looks for it in the task, so the list
stays the one source and the task is checked against it. The test encodes mise's documented rule
rather than rendering the template, which needs mise and is what the CI pipelines' first step does.

## Risks / Trade-offs

- [Nothing local renders the task] → The test catches a form that does not match the number of
  interpreters, but no other error in the template, and the full proof does not run the task; such
  an error would first fail the CI pipelines' first step, as this defect did. A check that renders
  the task (`mise run --dry-run bootstrap`, which takes seconds) would join as a proof gate or as a
  test that calls mise; it is left out here because it depends on mise being on the gates' path,
  which is not established.
- [A mise release changes the shape of `tools`] → The test would still pass; the CI pipelines'
  first step would fail, and the rule is read again from mise's documentation.

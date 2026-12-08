# Design: One Floor, One Ceiling, One Session Set

## Context

The owner set the supported range on 2026-12-04: floor 3.14, ceiling below 3.15, and the ceiling may
be raised later. The repository declares `>=3.12,<3.15` in ten manifests, installs 3.12.16, 3.13.18
and 3.14.10 through `.config/mise/config.toml`, derives the Nox `tests` sessions from that list, and
declares those sessions to the behaviour gate in `.ethos/profile.toml`. Three accepted requirements
name the range or the epoch; DR-0032 rules "Python 3.12 is the runtime floor"; and about forty records
repeat that sentence in their compatibility notes.

The range has one authoritative shape per carrier. Manifests carry what an installer reads; the
toolchain carries what a developer's machine installs; the profile carries what the behaviour gate
runs; the requirements carry what a reader may rely on; the record carries why.

## Goals / Non-Goals

### Goals

- Every carrier states the same range: `>=3.14,<3.15`, exercised on 3.14 alone.
- The limits stay declared, so raising the ceiling later is one edit per carrier and not a search.
- The change is mechanical enough that a reader can check it line by line.

## Non-Goals

- No free-threaded build, no `concurrent.interpreters`, and no rewrite of a module to use a 3.14
  feature it does not need. Adoption follows what removes a workaround or a hand-written step, not
  what is merely newer.
- No API change; the one behaviour change is the time order of the generated identifiers.
- No emulation, shim or fallback for 3.12 and 3.13: those releases leave.
- The forty earlier records' compatibility notes are not rewritten; DR-0032 says how to read them.

## Decisions

1. **One session on one interpreter.** The `tests` session list comes from the toolchain, so the
   single entry `3.14.10` yields `tests-3.14` alone; `coverage` and every other session keep running
   on the first interpreter. Nothing names `tests-3.12` or `tests-3.13` after the change.
2. **Ruff and ty follow the floor, not the ceiling.** `py314` and `3.14` let the linters accept what
   3.14 offers while still refusing syntax that a future interpreter alone would parse. The ceiling
   is a range bound in the manifests; no linter expresses it.
3. **The runtime constants take the floor.** `_ACTIVE_MIN_PYTHON` and `PYTHON_TARGET_FLOOR` are read
   by tests and examples that assert the floor; they move with it, and their messages with them.
4. **DR-0032 is amended; the forty records are not rewritten.** DR-0032 is the record that rules the
   floor. The repeated sentence in the other records is a compatibility note written at its date;
   the amendment states once that those notes describe the range at their date, which is true and
   cheaper than forty edits that would each need their own review.
5. **The changelog carries the entry under `Breaking`.** A consumer on 3.12 or 3.13 is refused by the
   manifest, which is a break even though no code changed.
6. **The code takes what 3.14 offers where it removes work.** Read on 2026-12-04 with Ruff's `UP`
   rules at `py314`: 257 findings, 225 quoted annotations and 32 default type arguments, all of them
   habits of an earlier target; they are fixed and formatted. The code added after that reading
   brought five more quoted annotations, read on 2026-12-09 and fixed the same way. Two runtime
   adoptions follow:
   `annotationlib.get_annotations` replaces `get_type_hints` and the `__annotations__` fallback,
   because under PEP 649 reading `__annotations__` evaluates the annotations and can raise the very
   `NameError` the fallback was there to catch; and `uuid.uuid7` replaces `uuid.uuid4` for event and
   correlation identifiers, whose time order is a property a reader of logs can use.
   The target also turns `TC001` to `TC003` on: at 3.14 Ruff treats an import used only in an
   annotation as typing-only, which is false here because `annotationlib` evaluates annotations
   at runtime; the three rules are ignored in the lint policy with that reason, and `B912` is
   satisfied by passing `strict`.
7. **What is examined and left, with its reason.** `compression.zstd`: nothing is compressed.
   `concurrent.interpreters` and `InterpreterPoolExecutor`: the resolution work is I/O-bound and the
   thread pool carries it; an interpreter pool would be measured first. Free-threading: it needs a
   free-threaded interpreter, which the toolchain does not declare. `except A, B:` without
   parentheses, t-strings and `dataclasses.field(doc=)`: style and documentation, no work removed,
   and each is a separate sweep over the same files.
8. **ETHOS 0.2.0-beta.14 is bound in this Change, not in one of its own.** The owner's goal moves
   every governed repository to the latest stable OpenSpec, 2.3.0, which 0.2.0-beta.14 carries.
   The same release admits a carrier at its tool's canonical path (its changelog, "Changed"), which
   the edits to `.config/checks/ruff/ruff.toml` and `.config/checks/ty/ty.toml` need. A rebind on
   its own would add a proof cycle and a Change that states no requirement. ETHOS 0.2.0-beta.13
   also moved the CI model to `jdx/mise-action` v5.3.0, so the lane that binds the release
   regenerates the projected workflow with `ethos lane project`; and OpenSpec's own validation now
   refuses a MODIFIED requirement longer than 500 characters, which none of the three here is.
9. **The matrix gate leaves while one interpreter is declared.** ETHOS runs the gate `behavior` on
   the first declared interpreter (read under 0.2.0-beta.14 from its native command), and the gate
   `python-matrix` ran the others, so that a proof runs the test tree once on each. With 3.14 alone
   the matrix has nothing to run, and declaring it would run the tree twice on 3.14. The
   interpreter-matrix tests require the gate exactly while a second interpreter is declared: a
   later ceiling that adds one adds the gate back with it.
10. **The code releases the urllib error responses it discards.** Python 3.14 warns when an
    `HTTPError`, which is a response, is collected unclosed, and the behaviour gate turns the warning
    into a failure. Whoever discards the error closes it: `HttpStatusError.close` releases the cause
    the adapter keeps, the API source calls it for each status it retries, and the DolphinScheduler
    control closes the error once it has read the body. The error a read ends with is raised on open,
    so that its caller may still read the body.

## Risks / Trade-offs

- A dependency of this repository may declare a floor above 3.14 or a ceiling at or below it; the
  re-resolution then fails, and the failure names the package to weigh. Read on 2026-12-04: the
  locked set resolves for 3.14 today, since the environment runs it.
- A developer machine that still has 3.12 or 3.13 installed will keep `python3.13` on PATH; nothing
  in the repository reads it, but a hand-made command might.
- Narrowing the range makes the release notes of 0.5.0 stale in one sentence about the supported
  versions; the notes of a released version are history, and the changelog entry of the next release
  states the new range.

## Migration Plan

The manifests, the toolchain, the lock, the sessions, the lint and type targets, the constants, the
specs and the documents go in one commit; the archive follows its proof. A consumer moves to 3.14 by
installing it, which the manifest then requires.

## Open Questions

None.

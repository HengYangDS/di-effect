# Proposal: Record the Checks That Fail Before a Proof, and the Residue Before a Retirement

## Why

Three frictions from one day's work, all of them in `CONTRIBUTING.md`'s account of how a change is
checked and landed.

Two failures reached the full proof and nothing earlier. A TOML file ended with a second trailing
newline, which `config-quality` and `source-format` refuse, and four audit records named a package
the lock no longer carried, which `dependency-audit` refuses. Each cost a failed proof, a second
Change to repair it and another proof cycle. Neither check is part of `mise run check`, and the
document does not say what to run before a proof.

The lane retirement refused twice on ignored residue the flow never names: the Nox reports, `var`,
`.venv`, and a `.git` directory that a test had left inside pytest's basetemp.

One sentence is false. It says `mise run check` leaves out "two of the three Python versions", while
`.config/mise/config.toml` declares one interpreter, `3.14.11`, and `noxfile.py` takes its `tests`
sessions from that list.

## What Changes

Three passages of `CONTRIBUTING.md`, and nothing else:

- the sentence that names the sessions `mise run check` leaves out states the five that are left out
  for one interpreter;
- a step in "Propose and land a change" names what to run before a Change is archived: the
  formatter check on the files it touches, the `audit` session after a lock or policy change, and
  `mise run check`; with the one fact about the proof's own Ruff that makes a `# noqa` useless there;
- a new section "Close a work lane" states what a retirement refuses and the order that clears it.

Out of scope: any other file, any ETHOS change, and the content of any check.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. These are instructions for a person working in the repository; no requirement states them, and
no check reads this file's prose.

## Impact

- `CONTRIBUTING.md` only.
- No product code, dependency, lock, test or workflow.

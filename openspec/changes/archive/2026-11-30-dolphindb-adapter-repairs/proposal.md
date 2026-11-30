# Proposal: Repair The DolphinDB Adapter Against The Real Client

## Why

The study `docs/research/dolphindb-ecosystem.md` compared the DolphinDB adapter on 2026-11-15 with the
vendor's Python client 3.0.6.2 and a started server 3.00.6. It found five defects that the unit tests
cannot see, because they run against doubles:

- The runner falls back to two methods, `runScript` and `runStream`, that the client does not have.
- Protocol and compression values are validated as names, where the client's constants are the integers
  0 to 3.
- A keyword alias rewrites the current name `enableASYNC` to the deprecated `enableASYN`.
- The runner raises when a script returns nothing, which the server reports as success. Unit tests pin that
  rule; no requirement states it.
- A parameter mapping that is not empty reaches the client as a positional argument: the request fails with
  a socket error, and the session refuses every later call.

The maintainer repeated the last two with the product's own runner against a started server (image
`v3.00.5`, client 3.0.6.2). The parameter path is not a corner of the adapter. The DolphinDB source and the
client-backed sink of `di-effect-data` call the client's `run_script` with a mapping that always holds the
target table, which the source spec requires, so through the adapter's client they always take the failing
path. That is read from the code and joined with the reproduced failure; the two connectors were not run
against a server. The quant daily example works because it calls the runner directly with an empty
mapping.

The owner admitted it on 2026-11-28 with the maintainer's answers to its two open points. A script
without a result is a successful run: the server reports it as one. The repair does not wait on whether a
consumer outside this repository uses the DolphinDB source or sink: the answer would not change what the
adapter must do, and 0.5.0 is a breaking release. The reasons are the maintainer's. Its work begins after
the groups of `ruling-and-code-repairs`, in the order that the maintainer proposed and the owner admitted
on 2026-11-28 (decision 21 of `docs/research/ruling-and-code-differences/decisions-14-to-22.md`), and it
then gains its requirements, design and tasks.

## What Changes

- A script that returns no value is a successful run. A caller that needs a value says so, and only then
  is a missing value an error.
- Parameters reach a script as the uploaded dictionary variable `params`, and the sink's data as the
  uploaded table variable `data`; a mapping is never passed to the client as a positional argument.
  The owner chose this on 2026-11-30, when the design found that the client-backed sink never hands
  its data to the client (design, Decision 2).
- The fallbacks to methods the client lacks and the keyword alias are removed. Protocol and compression
  values pass through as the client's own constants.
- The service tests run a script without a result and a script with parameters through the real client,
  and read and write through the DolphinDB source and sink of `di-effect-data`, on the server image the
  proof declares. The connector test comes first: it decides whether the source and the sink work at all
  today.

Out of scope: the Arrow protocol, whose upload fails in the two client versions the study tried; the
Python Parser, catalogs, compute groups, clusters, plugins and stream engines, which the kit does not
test; the storage layout of the quant daily example; the image tag of the proof stack, which the supply
task of the Change `tooling-core-runtime-convergence` moves.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: the requirement "DolphinDB Scripts Receive Their Inputs By Name", on what a
  DolphinDB script run returns and how its parameters and a sink's data reach it.

## Impact

- Behaviour: a caller that relied on the error for a script without a result no longer gets it unless it
  asks for a value. The changelog of the release that carries this Change says so.
- Code: the script runner, the session wrapper, the client protocol, the session factory and the
  connection configuration of the DolphinDB adapter, and how the DolphinDB source and sink of
  `di-effect-data` hand their parameters and data to it, with their unit tests; four service tests
  and the two scripts they run.
- Records: the study holds the dated facts on the server, the client and the images, the three trials,
  and the review triggers.

Owner: the repository owner. Next action: the tasks of `tasks.md`. Read again: when its work begins.

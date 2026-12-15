# Design: Move Generated Output From `var/` to Its `build/` Homes

## Context

ETHOS's artifact topology (`contracts/artifacts/topology.toml` in the installed product) allows
generated output only under `build/runtime/tool-cache`, `build/runtime/work`, `build/evidence`,
`build/ethos`, `build/artifacts`, `.venv` and `.cache/local-state`, and it denies generated files
under `packages/`. The repository-family rules repeat the same `build/` layout.

di-effect's `var/` convention predates it. The writers found in the products, the examples and the
test harness, and where each goes:

| Writer                                                               | Old default                                               | New default                                                    | Kind                                        |
| -------------------------------------------------------------------- | --------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------- |
| IR store (`di-effect-data`)                                          | `var/artifacts/ir-cas`                                    | `build/artifacts/ir-cas`                                       | local artifact, rebuilt from pipeline specs |
| Topology boundary report reference (`di-effect-data`)                | `var/artifacts/coordination/…json`                        | `build/evidence/coordination/…json`                            | machine evidence                            |
| Resource audit log (`di-effect-cli`)                                 | `var/artifacts/resources/audit.jsonl`                     | `build/evidence/resources/audit.jsonl`                         | machine evidence                            |
| Plugin cache (`di-effect-cli`)                                       | `var/cache/cli_plugins.json`                              | `build/runtime/tool-cache/di-effect/cli_plugins.json`          | tool cache                                  |
| Plugin snapshot (`di-effect-cli`), written when the directory exists | `var/reports/system/cli_plugins.json`, when `var/` exists | `build/evidence/system/cli_plugins.json`, when `build/` exists | machine evidence                            |
| Plugin scaffold (`doctor init`)                                      | `var/plugins/<name>`                                      | `plugins/<name>`                                               | authored source                             |
| Examples' run artifacts                                              | `var/artifacts/e2e`                                       | `build/runtime/work/examples/e2e`                              | working state                               |
| Examples' hot-path data map and DolphinDB fallback files             | `var/tools/data_map/`, `var/tools/hot_path/`              | `build/runtime/work/examples/hot_path/`                        | working state                               |
| Examples' exported deployment payloads (Prefect, DolphinScheduler)   | `var/artifacts/<stack>/…json`                             | `build/artifacts/examples/<stack>/…json`                       | local artifact                              |
| Guides' sample data                                                  | `var/data/examples/`                                      | `build/runtime/work/examples/data/`                            | working state                               |
| Hypothesis's example database (tests)                                | `var/cache/hypothesis`                                    | `build/runtime/tool-cache/hypothesis`                          | tool cache                                  |
| Requested test reports (tests)                                       | `var/reports/tests`                                       | `build/runtime/work/pytest/reports`                            | working state                               |
| Integration DuckDB file (tests)                                      | `./var/data/duckdb/warehouse.duckdb`                      | `build/runtime/work/duckdb/warehouse.duckdb`                   | working state                               |
| Isolated child interpreters (tests)                                  | bytecode in `packages/*/src`                              | none                                                           | —                                           |

## Goals / Non-Goals

Goal: nothing in di-effect writes under `var/`, nothing generated lands in a source tree, and a
retired lane holds only `.venv/` and `build/`.

Non-goals: the override variables and options, which keep their names and meaning; the path
scanner's default skip list in `di-effect-stdlib`, which skips `var` in the projects it scans and
declares no home; the archived Changes and the released sections of `CHANGELOG.md`, which are
history; ETHOS's classification of `build/` as one entry at retirement (ETHOS gap 6, accepted
upstream).

## Decisions

**D1. Each output goes to the home ETHOS's topology names for its kind.** A cache that later runs
reuse goes to `build/runtime/tool-cache/<tool>`; working state and scratch output to
`build/runtime/work/<purpose>`; a record of what a command observed to `build/evidence/<subject>`;
an output that is built to be consumed or deployed, and rebuilt from source, to `build/artifacts`.
The table above applies this to each writer.

**D2. Defaults move; the override variables and options stay.** `DI_EFFECT_IR_CAS_ROOT`,
`DI_EFFECT_E2E_ARTIFACTS_DIR`, `DI_EFFECT_EVIDENCE_DIR`, `--plugin-dir`, the audit path argument and
the examples' output options keep their names and meaning, so a user who names a directory keeps
it. A user who relied on a default finds the output under `build/`; `CHANGELOG.md` says so.

**D3. The plugin snapshot keeps its condition, on the new root.** It was written only when the
working directory already had a `var/`, so a project that did not use the layout got no file. It is
now written only when the working directory has a `build/`.

**D4. A plugin scaffold is source.** `doctor init` writes files a user edits and installs, so it
defaults to `plugins/<name>` under the project root, which is not ignored, instead of a generated
home.

**D5. The test harness keeps its own output under `build/` and writes none into source trees.**
Hypothesis's database and the requested reports default under `build/runtime/`. Before collection,
because some example modules write pipeline IR when imported, the harness sets
`PYTHONDONTWRITEBYTECODE=1`, so the children that read the environment write no bytecode; a child
started with `-I` ignores that variable and passes `-B` on its command line, as
`test_doctor_injectors` and `test_task_invocation` already do. The products now write under
`build/` by default, so the harness needs no variable to move them.

**D6. Tests that depend on the working directory run in their temporary directory.** The export
contract test keeps a relative store path, which its snapshot records, and changes directory to
`tmp_path` first. The `doctor plugins` tests change directory too, so that the command does not
write its snapshot into the checkout's `build/`.

**D7. `var/` leaves the ignore and exclusion lists.** Nothing writes it any more. A `var/` left in an
older checkout then shows as untracked, which prompts its removal instead of hiding it.

**D8. No specification delta.** No accepted requirement names an output path. The change is checked
by a focused test of the harness's homes, by the updated tests of each moved default, and by the
retirement preview of this Change's own lane after the proof.

## Surveyed

`tool-survey` found no Skill, plugin or CLI that covers this. The Change uses the native
mechanisms: ETHOS's topology for the homes, pytest's `tmp_path` and `monkeypatch.chdir`,
Hypothesis's `DirectoryBasedExampleDatabase`, and CPython's `-B` and `PYTHONDONTWRITEBYTECODE`.

## Risks / Trade-offs

- A user who relied on a default path must look under `build/`, or set the override. The trade is
  one layout across products, examples and repository instead of two.
- `build/` is a common directory name, so the plugin snapshot is now written in more projects than
  before. It writes one small file under `build/evidence/system/`.
- A new test that starts an isolated child without `-B`, or new code that writes under `var/`,
  brings the residue back; the retirement preview after each proof shows it.

## Verification

- The focused test fails when a harness home is moved back into the checkout outside `build/`.
- The tests of each moved default assert the new path.
- The unit and integration trees, run in the lane with a `var/` created beforehand, leave nothing
  new outside `.venv/` and `build/`.
- After the full proof, which runs after the archive, the lane's retirement preview lists nothing
  outside `.venv/` and `build/`.

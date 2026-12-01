# Design: Derive The Repository From Its Product

## Context

The earlier form of this Change repaired the repository's own governance machinery owner by owner. Measured on
2026-11-14 at `f3b839840`, 257,050 of 318,933 source lines and 9,912 of 13,294 tests govern the repository
itself; no product package imports `di_effect_tooling` or `di_effect_cli`; and ETHOS, to which the repository
is bound, owns the same responsibilities natively. The owner approved on 2026-11-14 that the repository be
derived again from what it is for. [Proposal](proposal.md) states the scope; [tasks](tasks.md) the order.

## Goals / Non-Goals

Goals: the repository holds the product, its tests and examples, and only the declarations the base reads.
Python 3.12-3.14, the 500 effective-line ceiling, coverage of 95 and signed, hosted proof are unchanged.

Non-goals: no facade, alias, forwarding module or compatibility release for a retired command or distribution;
no local replacement for an ETHOS capability; no change to product behaviour beyond the moves listed here.

## Official vs Repo-Local Boundary

ETHOS owns lanes, admission, hooks, the governance audit, formatting, proof, pipeline projection, landing and
publication. OpenSpec owns Change artifacts under its official `spec-driven` schema. uv owns Python resolution
and the lock; mise owns the toolchain and the verbs `bootstrap`, `check` and `fix`; Nox owns sessions that
need an interpreter matrix or services; each native tool owns its own carrier under `.config/checks/`.
di-effect owns dependency injection, the effect algebra, the data-platform packages, their examples and
resource packs, and a product CLI of `init`, `doctor`, `resources` and `orchestration task invoke`.

## Decisions

- **One Change, staged commits.** The lane cannot pass the governance audit before the retirement (at
  `f3b839840` about 1,480 of 2,144 gaps sit in retired trees), so the stages land together. Each stage is
  proved on the lane before the next begins, and the product tests pass after every commit.
  The stages land as one signed commit on a lane cut from `dev`, of the tree that the ruling "The landing
  carries this Change alone" names; this lane's own commits stay untouched as a local branch and are neither
  published nor landed. The owner agreed to the one-commit form on 2026-11-19, with a read-only rehearsal
  first; the lane `work/20261121-land-product-tree` was cut for it on 2026-11-21. So the commit-policy gaps of
  this lane's own range (task 7.4) reach neither the landing nor a publication.
- **Consumers retire before providers.** The harness, the examples and the CLI are freed while the tooling is
  still present (task 3); the tooling and control plane are then deleted (4.1); what they alone consumed
  follows (4.2): the runtime-plan bridges, `contracts/repo` and the governance kernel. A provider is never
  deleted while a tracked consumer imports it.
- **The control plane leaves before the new proof path is built.** Once the console script no longer
  reaches the registry commands, the old gates cannot run, and the CLI manifest names the tooling only for
  the two subtrees that 4.1 deletes. Building the workspace first would lock fourteen distributions and then
  the kept set. Between 4.1 and 5.6 the acceptance is the product tests and the import contracts, run by
  hand; the files of the old toolchain stay until the new one is proved (5.7).
- **Retiring machinery is not maintained on the way.** From the first commit of task 3 the acceptance
  condition is the product tests, the import contracts and the ETHOS gates. The tooling's policy tables,
  command registry, help locks and tests are not updated to follow the moves; they leave in 4.1.
- **Kept set.** `core`, `stdlib`, `adapters`, `data`, `orchestration`, `governance` (catalog, lineage, policy,
  runtime), `observability`, `test` and `cli`. The product tests alone cover the kept sources above
  95%, so one floor of 95 replaces the two coverage scopes and the dated deviation of the
  governance scope.
- **Packages without a consumer retire.** `surface`, `ai` and `security` are imported by nothing but their
  own tests. A package returns when a consumer needs it.
- **Observability is kept.** `di-effect-observability` is the family's only implementation of the hook
  specifications that `di_effect_core.hooks` keeps (logging, metrics, OpenTelemetry), and the data-platform
  guides present it as part of the kit. It was removed in `6aeb5da45` under the criterion above and
  restored by the owner's decision of 2026-11-14: "no importer inside the repository" does not apply to a
  plugin package of a library, whose consumers are outside. It imports `di_effect_core` only and sits in
  the layer of `adapters`, `governance` and `test`.
- **Coordination features are dropped, not moved.** Agent notes, work-tracking projection, the autonomy and
  Temporal maintenance runtime, opportunity scans, decision graphs, architecture-graph generation and client
  MCP projection have no consumer but their own commands and tests.
- **The product CLI is built on Cyclopts.** The owner chose it on 2026-11-14; the sibling data-management
  repository already uses it, so both families share one command framework. Typer and Click leave the
  kept tree with the tooling's command registry and its wrappers around them. Option names, defaults,
  environment variables, report output and exit codes of the kept commands do not change; help text follows
  the framework.
- **uv and mise replace Pixi.** Every distribution here is pure Python built by hatchling, with no C, C++,
  Rust or Cython source (measured 2026-11-14). Pixi therefore acts only as a second toolchain owner and a
  second Python lock, which the base rules a defect. A repository that gains native code adds a
  native-environment owner then; it is not kept here in advance.
- **An `all` extra installs.** Measured on 2026-11-14, all 60 extras resolve alone, and three pairs cannot
  coexist: `data[soda]` with `data[dask]` (the last soda release requires a 2023 Dask), `data[soda]` with
  `governance[openmetadata]` (two upstream ANTLR pins), and `governance[openmetadata]` with
  `adapters[boto3]` (every stable release caps boto3). The owner decided the same day: `soda` leaves
  `data[all]` and `openmetadata` leaves `governance[all]`; both stay installable on their own, and the
  workspace lock of task 5.1 declares them in conflict with what they exclude and refuses pre-releases of
  `openmetadata-ingestion`. No floor is lowered. The five separate requirement locks that hid these
  conflicts leave with the proof path. On 2026-11-15 `soda` was removed instead: its only release line pins
  `distributed` 2023.7.1, which carries a known advisory (CVE-2026-23528), and cannot coexist with the
  product's Dask. The conflict declaration shrinks accordingly to `governance[openmetadata]` against
  `adapters[boto3]` and `adapters[all]`, and `data[all]` lists every extra.
- **mise declares every interpreter of the matrix.** Found on 2026-11-15: the toolchain declared 3.12
  only, so the matrix sessions bound whatever interpreters the host provided, and on a runner without
  them uv would have downloaded an unpinned build during the proof. Read on 2026-11-15: the Python page
  of mise (several versions may be declared; the first provides `python`, each provides its versioned
  executable) and the Python-versions page of uv (uv searches its own installations, then `PATH`, and
  downloads a missing version unless `python-downloads` forbids it). Chosen:
  `python = ["3.12.16", "3.13.18", "3.14.10"]`, each locked by checksum for the three lock platforms,
  with `python-downloads = "never"` and `python-preference = "only-system"` for uv, so that a missing
  interpreter fails and an installation of uv's own cannot stand in. Rejected: interpreters managed by
  uv (a second owner of the toolchain, pinned by no lock) and one container image per interpreter (the
  macOS runners have none). Cost: two more interpreter downloads per platform at supply. Boundary: the
  range follows `requires-python`; a new minor version enters both in one change. Since 2026-11-22
  `noxfile.py` reads the list from the toolchain instead of repeating it, and runs its other sessions
  on the first interpreter.
- **A proof runs the test tree once on each declared interpreter.** Decided on 2026-11-22 by the
  maintainer, under the owner's delegation: `python-matrix` runs `tests-3.13` and `tests-3.14` and
  leaves the first declared interpreter to the gate `behavior`, which ETHOS runs itself. Reason: in
  0.2.0-beta.11, the release bound then, `behavior` took the locked interpreter, in that release the
  Python that `mise which python` names and so the first one declared (3.12.16), while `python-matrix`
  ran the three `tests` sessions, as read on 2026-11-22 in that release and in a whole run of
  2026-11-21. A proof therefore ran the tree four times, Python 3.12 twice. Under 0.2.0-beta.12,
  bound on 2026-11-28, a whole observing run that day read the same interpreter (3.12.16).
  ETHOS's maintainers, asked
  on 2026-11-21, in a question that named 3.14 as the doubled interpreter, which form they want of an
  adopter with a matrix, answered without naming one: the provider-run gate stays for the coverage
  floor, and the matrix is reduced to the interpreters that gate does not run. Rejected: mapping the
  command gate as `behavior` with three sessions, the form of two governed repositories that have one
  session each (by that answer three sessions would judge the floor with no owner); a leg of the
  provider on each interpreter (the requirement of the base that is cited below says that a gate does
  not run the probe as a leg). Compared: the `tests-3.12` session and ETHOS's own run read the same
  pytest and coverage carriers over the same tree, and ETHOS's run adds `-W error` and an event log,
  so the run that stays on 3.12 is the stricter of the two. Gain: a proof runs one test session fewer.
  Cost: the run on 3.12 rests on the base. Its requirement "A suite leg records coverage and decides
  no floor" (`quality` specification at v0.2.0-beta.11) has a proof attempt's test gate run "on the
  locked interpreter"; which of the three interpreters locked here that is, no requirement fixes, and
  the bound release takes the one that `mise which python` names. Held by
  `tests/unit/repository/test_interpreter_matrix.py`: the behaviour obligation maps to the gate that
  ETHOS runs itself, and both gates are in the proof; the first declared interpreter and the matrix
  sessions are the toolchain's list, each once; every
  session's reports are declared; and the release under which the interpreter of `behavior` was read
  is recorded there, so that a bind of another release fails a test until that gate's native command
  is read again; the record leaves when a requirement of the base fixes which locked interpreter the
  gate takes. Unchanged: the `tests` session keeps the three interpreters for a developer's run; each
  matrix session still fails below the carrier's floor through pytest-cov; only ETHOS's own run passes
  `-W error`.
- **The Mise floor is the release that the CI guest runs, tried with this lock.** The GitLab jobs run
  on the macOS shell runner pair in the owner's CI guest and use that guest's Mise; the generated
  GitLab file installs none, so the guest's release is the floor. Mise refuses a configuration whose
  floor is above its own release, so the first `mise` line of a job would be refused there (tried on
  2026-11-21 in a runner's account). Decided on 2026-11-21 by the maintainer, under the owner's
  delegation, in this ruling's earlier form (`89d471cc8`), which also settled the survey of seven
  governed repositories and the alternative of no floor. `min_version` was `2026.11.8` from
  2026-11-15, with no recorded reason; `2026.11.7` from 2026-11-21, the guest's release that day, with
  which a runner's account installed the six locked tools from this lock and ran `mise run bootstrap`;
  and `2026.11.12` from 2026-11-23, when the guest's shared Mise moved to it. On 2026-11-26 the owner
  directed, in words relayed to this repository, that every ETHOS-governed repository move to the
  latest stable Mise, which is 2026.11.14 (published 2026-11-24, so the 24-hour hold is met); the
  guest's shared Mise runs it, as ETHOS's repository governance read in a login shell of each of the
  guest's runner accounts with the runner's `PATH`, and the floor follows it from that day. The GitHub
  supply, `[supply] mise_version`, moves from `2026.11.12` to the same release: the GitHub jobs' own
  `mise` lines would refuse a floor above it, and the two forges keep naming one release. Tried with
  this lock on a scratch clone of this tree on the workstation, under Mise 2026.11.14:
  `mise ls --current`, `mise install --locked --dry-run` (offline, with every tool already installed)
  and `mise run bootstrap` pass, and the eight gates pass on the same tree. No job of either forge has
  run with this floor. Cost: a Mise older than 2026.11.14 is refused until it is upgraded; Homebrew
  offers 2026.11.14.
- **Nox replaces tox.** Sessions cover what a provider does not run by itself: the interpreter matrix,
  integration against compose stacks, dependency audit and type check. Each is bound as a verified command
  gate until the base ships a provider for it.
- **Documents are read as Markdown; the Sphinx build and the hosted site leave.** The owner decided this on
  2026-11-15. Measured at `3fab48c34`: the hosted configuration installed only the `docs` extra of
  `di-effect-core` (Sphinx, MyST and a theme the configuration does not use), while `docs/conf.py` loads
  the Furo theme and three extensions that extra lacks; the API reference covered four of the nine
  distributions and one that this Change removes; no tracked Markdown file uses a Sphinx or MyST directive
  or role; no gate ran the build. Alternatives compared: repair the build and bind it as a gate (24 locked
  packages, one pre-release pin that Furo requires, and the Mermaid command with a browser on the build
  host, for a site without a reader); move to another site generator (the same absence of a reader); keep
  the files unbuilt (a claim that nothing proves). Trade-off taken: no rendered API reference and no
  search across pages; docstrings in the source remain the API reference. With the build go the `docs`
  session and dependency group and the `docs` extra of `di-effect-core`, which put Sphinx into every
  installation of `di-effect-core[all]`. Boundary: a published reference may return when a reader asks for
  it; it is then built in the pipeline from a dependency group, never through a product extra.
- **`system/surfaces.toml` stays, as the declaration it is.** ETHOS reads it as the environment values and
  host executables that repository files may name. Of the 72 values and eight executables declared, kept
  files read ten and one; the other 62 and seven leave, and the reference closure of ETHOS reports the
  same gaps for the tree with and without them. One value that `di-effect-cli` read without a declaration
  is added (`DI_EFFECT_RESOURCE_RULES_POLICY_PATH`).
- **A service stack stays only with a session that starts it and a test that talks to it.** Measured at
  `7d3930a76`: eight of the twelve Compose files under `tools/` hold a service that cannot run, because
  its entrypoint calls the removed launcher or it builds the tooling's image; eleven join a network that
  only that launcher created; the eight connector integration tests open and close a connection at most;
  every port is published on all interfaces with default credentials. Kept, and proved by the `services`
  session: `integration` (PostgreSQL, MySQL, Redis, RabbitMQ and Redpanda; DolphinDB under the profile
  `heavy`) with a round trip through each connector factory and the quant daily pipeline, and `lineage`
  (Marquez) with one OpenLineage event emitted and read back. Every other directory under `tools/`
  is removed: `bi`, `datahub`, `monitoring`, `dbt`, `data_map` and the README-only `dolphindb`,
  which no kept test talks to; the orchestrator stacks `airflow`, `dagster`, `prefect` and
  `dolphinscheduler`, which no session starts; the SQL Server service, whose client needs a system
  ODBC driver that the proof environment does not have; and the LikeC4 models, which no session
  renders or checks since the record that chose the tool (DR-0043) was withdrawn on 2026-11-15.
  DR-0050 selects the companion services the product stands behind and what proves each. Its
  OpenMetadata stack, its Collector stack and any orchestrator stack arrive with their proofs
  through the Change that carries that selection out, not through this one. Compared with keeping
  every stack as documentation: the unproved stacks were broken and nothing reported it. Compared
  with rebuilding the orchestrator stacks here, which this decision said until 2026-11-15: a stack
  rebuilt without a test that runs an exported pipeline is again configuration that cannot fail,
  and DR-0050 gives each of them a stack only together with that test. Cost: until that Change
  lands, the OpenMetadata and DataHub emitters keep unit tests on doubles only and the orchestrator
  adapters are proved by their unit tests alone. Boundary: a removed stack returns together with
  the test that needs it.
- **Pipelines are generated.** One CUE model yields both Forge files; their job runs the locked ETHOS proof.
  The hand-written workflows, their templates, the template-sync gate and the CI shell scripts leave together.
- **The proof runs on Linux and macOS; Windows is not claimed in 0.5.0.** Measured on 2026-11-15: no package
  manifest carries an operating-system classifier; three package modules branch on the platform, each for
  Windows (the long-path form of a path in `di-effect-core` and in `di-effect-stdlib`, and the wording of
  one hint), which a reading of 2026-11-16 found and the first measurement had missed; a scratch `mise lock`
  with `windows-x64` resolves the four tools; the hand-written workflow that this Change replaced ran the
  fast tests on a Windows runner; the 0.3.0 benchmarks were taken on Windows. No Windows host or runner is
  available to this lane. Compared: add the lock platform and a Windows runner to the generated pipeline now
  (its first evidence would be a hosted run after the release is cut, and ETHOS claims Windows only after
  native qualification); keep a hand-written smoke job beside the model (a second pipeline owner and a
  partial claim); name the platforms the proof ran on and qualify Windows in its own Change. Chosen: the
  third; the notes of 0.5.0 name the platforms. Boundary: the three Windows branches stay as they are, not
  exercised by this proof, and nothing here says that Windows fails; a known user of 0.4.0 on Windows moves
  the qualification before the release. Superseded by the Change `drop-windows-keep-remotes-independent`,
  which removes Windows support.
- **Breaking release.** Six distributions leave the published surface (`di-effect-tooling`,
  `di-effect-contracts`, `di-effect-compat`, `di-effect-ai`, `di-effect-security` and
  `di-effect-surface`) with 340 of the 359 commands of the `di-effect` command, counted on 2026-11-16
  from the registration data of `v0.4.0` and the help of the head; the version that carries the removal
  is 0.5.0 and its changelog lists every removed distribution and command group. The changelog keeps
  the parts of Keep a Changelog, which the ETHOS changelog check requires; what breaks a user stands
  under a sub-heading marked `Breaking` inside `Changed` or `Removed`. Compared with a part of its own
  named `Breaking`: the check refuses it, and with it the proof.
- **No requirement without a product consumer.** The first draft of `core-runtime` required that events and
  time come from an injected event bus and clock. The kept code publishes through the hook manager at every
  site, and the only consumers of the bus were in the removed kernel; the owner dropped the requirement on
  2026-11-14. The bus and clock protocols stay in `di-effect-core` as extension points; a requirement returns
  with the product consumer that needs it.
- **Records follow the product.** Decision records move to the ETHOS record form. DR-0049, Repository
  Governance by ETHOS, states the choice this Change carries out and replaces the eight records whose
  subject is retired (0038, 0039, 0042, 0043, 0045 to 0048). ETHOS keeps no record that is not in force,
  so their files leave and the index keeps one line for each number, with its date, its successor and
  the commit where the file last existed; the five records of the two earlier series leave the same way.
  Records 0040, 0041 and 0044 carry the package topology and the import contracts of the kept
  distributions: they keep that ruling and lose the part about removed machinery. Each converted record
  says how the code stands against its ruling on the day of the conversion; a difference is stated as a
  fact there and decided afterwards, as an amended ruling or as a defect.
- **Intent that is not yet admitted is a draft Change, in this lane.** What this Change finds and does not
  carry out (the selection of DR-0050, the defects of the DolphinDB adapter, the rulings that the code no
  longer follows) is written as a Change of its own that holds its metadata with `skip_specs` and a
  proposal, and gains requirements, design and tasks when the owner admits it. Compared with a note in a
  work folder or in a session: those are not in the repository and end with the session. Compared with
  tasks added to this Change: they would bind product work to the retirement and delay its landing.
  Compared with a lane of its own: the draft cites records and dossiers that exist only in this lane until
  its tree lands. With the ETHOS release bound on 2026-11-15 and one draft present, strict validation
  accepts the draft, and the previews of status, proof, landing and archive report the same gaps as before
  when the Change is named; without a named Change the lane is refused as ambiguous. The rule that follows:
  every lane command and every commit in this repository names its Change. Boundary: the landing and the
  archive themselves were previewed in a lane that cannot land yet, not applied.
- **The landing carries this Change alone; the drafts return later.**
  ETHOS's hosted line names no Change, so every Change whose status is `in-progress` or
  `no-tasks` counts as active, and the plan is refused as ambiguous once a proof has material
  changed paths (found on 2026-11-21 on the host and in the guest). ETHOS's maintainers, asked
  which form they want, answered that day: main only, the drafts afterwards.
  The landing commit's tree is this lane's tree without the twelve files of the six drafts;
  each draft keeps its place in this lane and lands as a Change of its own after this one, so
  nothing is lost and the archive of this Change is not held back by them. What this replaces:
  the earlier reading of the landing — one commit for this Change plus one for each draft,
  seven at most — which the hosted line's ambiguity made impossible. Reported to the owner on
  2026-11-21. Reversible until the landing: a later commit can put the drafts back into the tree
  of this lane's head, at the cost of that ambiguity returning. Changed on 2026-11-28: the owner
  admitted five of the drafts, and they return together in one lane, one commit for each Change;
  `public-publication` stays a draft. The hosted jobs now run `ethos prove --host`, which resolves
  no Change before it runs the gates (read in ETHOS 0.2.0-beta.12); that day its OpenSpec gate
  passed this way on a scratch clone with six active Changes, where the proof without `--host` was
  refused as ambiguous. A full hosted run with several active Changes was not seen that day.
- **The study's questions are decided.** The owner ruled on 2026-11-17 that a question a study leaves
  open is not sent back: it is decided by the rulings in force and by what the governed repositories
  share, and the owner admits or overturns the result. The page
  `docs/research/ruling-and-code-differences/decisions.md`, with `decisions-14-to-22.md` beside it,
  holds the 22 decisions taken that day with their checks; for three of them the tree contradicted
  the fact that the first form rested on, and they were decided again on what was found. Three of
  the rules the page applies are rulings of this design (no requirement without a product consumer,
  records follow the product, breaking release); the page states the others. This Change carries
  two of the decisions: two deltas, for `package-isolation` and `layer-direction`, and the import
  contract `core-layers`, tried on a scratch clone before it entered, with DR-0044 amended to name
  it. The others are carried by the Changes `ruling-and-code-repairs` and
  `decision-record-amendments`, except decision 20, which `data-platform-companion-services`
  carries; the owner admitted all three on 2026-11-28.
- **Empty package markers get no docstring in this Change.** Measured on 2026-11-16 at `f7b7262b2`:
  `ethos status` reports no gap, and the plan of a full proof lists 417 gaps of three kinds: 355 package
  markers without a docstring, 52 names outside kebab-case and 10 tracked scripts. The next ruling takes
  the names and the scripts. A preview prints only the gaps that fit its budget of 16,384 bytes and names
  the file that holds the whole list. 355 tracked `__init__.py` files are empty, as they were at
  `7b47020a8`: 192 under `packages/`, 63 under `examples/` and 100 under `tests/`. They have been empty
  since 2026-05-10; a package marker here holds no code and no names by convention. Compared with writing
  a one-line docstring into each: 355 lines that restate a directory name, written to satisfy a check.
  Compared with removing the markers: the packages are regular packages on purpose, and import-linter and
  the wheel build read them. The owner ruled on 2026-11-14 that this rule reports and does not block from
  the next ETHOS release on, with its scope to be decided later. Consequence: these gaps blocked a full proof
  until 0.2.0-beta.11, which reports them; task 7.2 closed under 0.2.0-beta.12. A new package marker
  opens with a docstring, as `CONTRIBUTING.md` says, because the commit hook asks it of a new file.
- **Names and scripts.** The other 62 gaps of that plan are settled name by name. The ten retired scripts
  under `.config/ci/scripts/` were the 10 script gaps and 10 of the name gaps; they left with task 5.5 on
  2026-11-21, once ETHOS 0.2.0-beta.11, which admits a deletion under that prefix, was bound. The four
  example notebooks
  are renamed to kebab-case and the eleven files that name them repointed; no alternative was
  weighed, because nothing fixes the name of a notebook, while a Python module of the same stem
  keeps its name.
  `tests/allure_categories.json` and the sample `data_map_health_overrides.sample.toml` of the
  governance examples are deleted: no tracked file names either, and their readers left with the
  tooling distribution and with the guides rewritten on 2026-11-15. Compared with renaming them: a
  file that nothing reads would stay unread under a new name. The 14 names under `tests/snapshots/`
  are received, not authored: `tests/_snapshots.py` names each snapshot after its test module, which
  Python names. The tree is marked `linguist-generated` in `.gitattributes`, the remedy the name rule
  itself names for a generated path, and three facts that contradicted the word generated were
  repaired first. The JSON snapshots ended in a newline that the helper did not write: the helper
  writes it now, and the five snapshots it writes into an empty folder equal the tracked ones byte
  for byte. The formatter selected the JSON snapshots and refused one as tracked: the Prettier ignore
  file leaves the tree to the helper, as it leaves the two generated resource files. One snapshot had
  no test since 2026-05-10: it is deleted. Compared with a kebab-case layout written by the
  helper: it closes the names without the attribute, but the path of a snapshot then no longer
  repeats the path of its test module, and the formatter would go on judging files that a generator
  owns. Besides the name rule the attribute changes two things: admission accepts a new snapshot
  under the helper's name, and a forge that honours the attribute collapses the diff of these files
  in a review. The 21 names under `resources/packs/examples/` (19 files and the directory
  `quant_scenarios` in two places) are renamed to kebab-case, and with them the same segments of the
  19 resource identifiers that callers write:
  `res://di-effect/examples/ddb/examples/orders/load_orders@v1` becomes
  `res://di-effect/examples/ddb/examples/orders/load-orders@v1`. Decided on 2026-11-21 by the
  maintainer, under the owner's delegation and his direction of 2026-11-20 to settle such cases by the
  form that the governed repositories share. Until that day this ruling kept their form, because
  callers write these identifiers, and waited for an ETHOS profile table that names the manifest which
  fixes such names. ETHOS 0.2.0-beta.11, bound on 2026-11-21, ships that table,
  `[[identifier_sources]]`. It admits a name that a declared, tracked manifest carries; the resource
  registry carries these, so by ETHOS's text a declaration would admit them. It is not declared.
  Reason: by ETHOS's changelog the table is for a name that an upstream data contract fixes and that
  could be neither renamed nor truthfully marked received, and by this repository's reading these
  names fall outside that case: no data contract outside this repository fixes them, the pack is this
  repository's own, the registry and its lock are written from the file names by
  `di-effect resources lock`, and the names can be renamed. ETHOS's maintainers, who own the table,
  answered the same day that such names are outside its case: a registry generated from the file names
  restates them and is no evidence of them, and the rename is the right path. So the rule is applied
  as it stands. What the governed repositories share: ETHOS's repository governance answered on
  2026-11-21 that none of the 15 governed repositories it read, ETHOS itself among them, declares the
  table on `dev` or on a work branch; on 2026-11-20 it had answered that, in its records, one other
  repository was refused by the name rule, with a settlement not known here, and the rest raised no
  refusal. Also rests on: the name rule of 0.2.0-beta.11, which names these 21 at the head before the
  rename; the resolver, which puts no character class on a segment, the organisation segment
  `di-effect` holding a hyphen already; and trials on clones on 2026-11-20 and 2026-11-21, in which
  `di-effect resources lock` wrote the registry and the lock again and the `tests-3.12` session
  passed. Considered besides the declaration: marking the pack as generated, which it is not. Cost: a
  caller of 0.4.0 that names one of these identifiers changes it. That was the earlier reason to keep
  the names; the maintainer judges the break acceptable in 0.5.0, a breaking release, and the
  changelog says what to change. Words that only look like these names stay: the table names in the
  SQL, and the function, step and dataset names of the examples.
  `.github/CODEOWNERS` is deleted. Its name is fixed by a forge and the ETHOS contract admits it in no
  release, so it stood as a gap that only a later release could lift. The owner's direction of
  2026-11-17 is to judge such a question by what the governed repositories share: none of the thirteen
  repository families that ETHOS governed on the owner's workstation tracks such a file, a code review
  guide or a reviewer rule; review is the forge's protection of the branches and the landing of ETHOS.
  The file held one rule, for every path, and no tracked file or pipeline read it. Compared with
  waiting for the contract: the gap would have held the full proof for a file that the shared form
  does not have.
- **The release declaration has the shared form.** `.ethos/release.toml` is written on
  2026-11-17 as the governed repositories write it: the tags `v*` are protected, the forge that
  the one configured remote names is the peer `gitlab` with the role
  `organization_collaboration`, and accepted closeout mirrors the protected branches
  (`mirror = "accepted_ff"`, as nine of twelve declarations set it). Since 2026-11-21 the peer
  names its Git remote `gitlab`, as each of the eight governed repositories read on 2026-11-20
  names its GitLab remote; until then it was `origin`, which ETHOS admits for a repository with
  one peer, so the change follows the shared form and closes no gap. The local remote is renamed
  in the same step, in the Git configuration that every worktree shares. Two things are left out
  on purpose. A `github` peer, which every open repository of that set has: the owner ruled on
  2026-11-17 that this repository may be published to a public forge, and the draft Change
  `public-publication` holds what has to be true first, because a mirror carries the whole history.
  Read on 2026-11-23, 14 commits after `v0.4.0` add or remove a line that names a private
  repository: seven are on `dev` and in the history of the `gitlab` peer's `dev`, so a mirror
  carries them whatever the landing does; seven are only in this lane, which the one-commit landing
  leaves out. The landing commit will make an eighth: its patch removes the 25 lines in 11 files of
  `dev`'s tree that still name one. An attestation format, which two of
  the twelve declare: the release report lists
  its absence here as it does for the released repositories that leave it out.
- **Gates are read before the proof can run.** A plan runs no gate, and the releases that lift the
  gaps of the plan are bound on 2026-11-21 and about 2026-11-28, so what a gate refuses would first
  show on the day of the tag. On 2026-11-16 each gate of the full set was therefore run alone on a
  scratch clone of `c1fca6ebb`, with the host form of the bound release
  (`ethos prove --host --execute --gate`), which calls the provider or the command of the gate and
  issues no Attestation; that release refused the form as a one-gate selection for `static` and, on
  2026-11-17, for `behavior`, so their providers were called. The full set is 17 gates: the nine of
  the profile, the seven of the base, and `schemas`, on which `openspec` depends. Eight passed, six
  refused and three were not run that day: the advisory audit needs the network, and the two suite
  gates were left to the run of the whole suite. The provider of `behavior`, called on a clone of
  `bde456196` on 2026-11-17, passed, and the sessions that `python-matrix` and `dependency-audit` run
  passed at `c1fca6ebb` on Python 3.12, 3.13 and 3.14. Of the six, `config-quality` passed after the
  repairs of that day; `source-format` and `static` waited for the ten retired scripts to leave (task
  5.5); `markdown-links`, `markdown-lint` and `prose` were owned by task 7.2. All 17 passed at
  `ed1d11fbd` on 2026-11-21 (run B of `docs/research/check-and-suite-time.md`). A gate run outside a
  proof is evidence for planning and binds no commit: only `ethos prove --full --execute` at one
  signed commit proves the tree.
  In released text, which is the changelog below its unreleased section and the release notes of
  past versions, a link whose target has left the tree keeps its text and loses its target,
  because the text names the file as it was at that release and Git holds it at the release tag;
  a word that a prose rule flags there gets code formatting or the asked spelling, which is
  typography and changes no statement. The three pages under `openspec/` that still described
  the removed `di-effect repo openspec` commands are deleted, and so is the README of the archive,
  which instructed the same commands: the official OpenSpec with
  `openspec/config.yaml` owns the form of a Change, and `CONTRIBUTING.md` says how a Change is
  proposed and landed, so the documentation index links that section. Compared with a short new
  page in their place: it would say a second time what `CONTRIBUTING.md` says. The table rows of
  three release notes kept their links until 2026-11-20: a row that loses a target has to be
  padded again, and `ethos lane format --apply` refuses those pages over a `pip` command in a
  shell fence that they have always held, while the path and index admissions pass the same
  bytes. The ETHOS maintainers answered on 2026-11-17: the formatter's patch admission judges
  every reference of a touched page and subtracts only what the baseline owns, which is their
  defect; no declaration exempts released notes. They put its repair to the cut of
  0.2.0-beta.12 and advised to wait and not to write the padding by another admitted route,
  since two admissions would then give two answers in this history. On 2026-11-19 they
  withdrew that advice, the repair being in no release and in no draft, and left the route to
  this lane's own admissions on two conditions: the index admission of the exact patch passes
  on its own, and the first landing preview after the commit is read for a gap that names it.
  The index admission of the exact patch passed on 2026-11-20, before this commit. The twelve
  links to the README of the five removed packages keep their text and lose their target, and
  each table has the layout that Prettier gives it, rendered through ETHOS 0.2.0-beta.10 with
  the repository's configuration, the formatter that its `markdown-lint` gate uses;
  `ethos lane format --apply` is not called on these pages. Compared with waiting further:
  `markdown-links` would refuse the tree until a release that has no date.
- **Capabilities leave by deltas and by file.** Each of the 22 governance capabilities has a delta that removes
  every requirement, and the Change carries the retirement marker. Their files are deleted in the same commit:
  the official archive refuses to retire a specification that holds lines outside its title, Purpose and
  requirements, as all 22 do, and ETHOS simulates that archive in every proof plan. Git keeps their text.
  Product behaviour that only a governance capability stated is restated in `core-runtime` and the five
  product capabilities; the restatements were written from the code and its tests and are not yet each bound
  to a named test.

## Task Dispositions

Tasks 1.1, 1.2, 1.3, 1.7, 2.5 and 2.6 of the earlier checklist are withdrawn: each qualified machinery that
task 4.1 deletes. Tasks 2.1, 2.2 and 2.3 are withdrawn and restated for the target as 7.1, 7.2 and 7.3, so
that the groups stay in dependency order. No withdrawn identifier is reused. Checked tasks keep their
identifier, state and evidence reference.

The seven sibling Changes are withdrawn with this re-scope and their directories deleted; Git keeps them.
None is archived, because archiving would write requirements into capabilities that this Change removes. The
one commitment among them with a kept subject, README entrances for the kept documents, is carried by 6.2.

## Risks / Trade-offs

- Computed imports and plugin entry points escape a static scan: the proof of independence is an environment
  without the retired distributions, not the scan.
- Coverage over the packages is above the floor of 95; `data` and `orchestration` sit below 95 on
  their own, which the single floor allows. The margin is raised by tests of unexercised paths, not by
  exclusions.
- External users of the released wheels are unknown; the removal is announced in the changelog and is not
  softened by a compatibility package.
- uv must resolve every extra on every supported platform and interpreter; a group that cannot resolve is
  reported and held, not dropped silently.
- Eight stacks under `tools/` started through `di-effect tools` commands whose launcher was removed
  before this Change was re-scoped, and three built the tooling's image. Task 5.8 rebuilt the two kept
  ones, which the `services` session starts, and removes the rest; an emitter or adapter whose stack
  left stays proved against doubles only until the Change that carries out DR-0050 proves it.
- ETHOS 0.2.0-beta.10 refused any admission under `.config/ci/scripts/`, a deletion included, so the ten
  retired pipeline scripts stayed tracked and unused; the base accepted this as its own defect on
  2026-11-15. ETHOS 0.2.0-beta.11 admits the removal, and the scripts left on 2026-11-21. With them left the
  static gate's request for a shell linter, which the toolchain does not declare.
- The behaviour gate asks every file without a role for evidence. Examples are declared documentation
  (`ethos-role=docs` in `.gitattributes`) because the example tests run them.

## Migration Plan

Task 3 frees the product from the tooling. Task 4 removes the control plane and what only it consumed, in
dependency order. Task 5 builds the native proof path on the kept packages and then removes the files of
the old toolchain. Task 6 brings the records to the product. Task 7 qualifies the result. On 2026-11-14 the
open groups were renumbered once, before any of their tasks was checked, to state this order.

Lifecycle effects belong to ETHOS and are not tasks: the proof at the one signed landing commit ("One Change,
staged commits"), landing with the release branch renamed from `master` to `main`, publication to both Forges
with hosted acceptance and protected-ref readback, the signed tag `v0.5.0`, and the archive of this Change.

## Open Questions

Whether `governance` (20 files) folds into `data` is left to a later Change. Whether the base admits providers
for dependency audit, type check and the interpreter matrix is the base's decision; the command gates stand
until then.

Intents this Change sets aside, each for its own Change when a consumer asks for it: native qualification
on Windows (superseded by `drop-windows-keep-remotes-independent`); proof of the DataHub and OpenMetadata
emitters against a running service; an observability example whose metrics a dashboard charts; a published
API reference built in the pipeline.

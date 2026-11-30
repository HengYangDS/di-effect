# Design: Amend The Rulings Whose Words No Longer Fit The Ideal

## Context

See `proposal.md` for why and what. The facts below were read on 2026-12-01 at `dev` commit
`6f2cd3eb0`.

- Order. Every Change before this one in decision 21's order has landed: the access-model removal,
  the supply refresh, the five repair groups of `ruling-and-code-repairs` (A
  `import-contract-repairs`, B `resolution-and-run-boundary-repairs`, C
  `error-hook-and-runtime-helper-repairs`, D `pipeline-metadata-ir-and-export-repairs`, E
  `version-floor-repairs`), `dolphindb-adapter-repairs` and `data-platform-companion-services`. So
  every item of the judgment of 2026-11-28 is in the code, and each record that an item changes can
  be amended once, now.
- Records. The groups touched the records they named only in links, paths and stop-gap sentences
  ("which 0.5.0 removes"); none wrote a change-table line for the rulings this Change amends. The
  rulings are still the words of the study's rows, with line numbers that moved.
- Reading. Three readers read every row of units U31 to U56, of U17 and U19, and every bullet of the
  proposal, against the current record and the current code: 120 entries, of which 112 amend a
  record or a spec, 7 need nothing because a record already says it or no difference is left
  (DR-0002:221 and :225, DR-0029 appendix:73, DR-0040:161 and :170 among them), and 1 names a
  sentence that DR-0041 does not hold. The same readers read every row judged for the code, the 42
  that no one had checked among them: all held but two, below.
- Not held. DR-0007:211 says that each resolver emits the error event with the exception types that
  it lists; both now catch every exception and raise it again. And the placement rule of U18: as the
  proposal words it, `di-effect-adapters` holds the bindings to databases and caches, but
  `di_effect_data.checkpoints.stores` holds a PostgreSQL and a Redis checkpoint store, and
  `di_effect_data.io.storage` a Delta Lake binding. Group D moved only the broker clients (the owner's
  answer to U18's first entry); U18's second entry, the connectors of `di-effect-data`, is still open
  with the owner.
- Left stale by the repairs. The readers found sentences outside the study's rows that the landed
  items made false: DR-0004:149-152 (U3), DR-0007:175 and :182-189 (U6), DR-0009:199-201 (U21),
  DR-0010:156-160 (U5), DR-0011:166 (item 3); DR-0034:257 and DR-0035:266-268 (item 14's default);
  DR-0036's sentences that each extension is versioned on its own and that the limit errors are
  `ContractError`; `packages/README.md:73-75`; and the sections of DR-0041's appendix that rest on the
  withdrawn kernel skeleton.
- Specs. Group D restated `pipeline-ir` "Mandatory Audit Envelope" and the `data-platform`
  requirement now named "Generic Multi-Source Fusion". `pipeline-ir` "Substrait-Based Logical Query
  IR" and `ir-governance` "Substrait Logical Boundary" still state a Substrait payload that nothing
  builds. The active Change `tooling-core-runtime-convergence` holds the deltas that remove the
  worker-fabric requirement, the kernel grammar and the Rust hashing of `ir-governance`; they leave
  the accepted specs when it archives, with the 0.5.0 release.

## Goals / Non-Goals

Goals: every record that a row, an item or a decision names says what the ideal is, as the judgment
of 2026-11-28 and decisions 1 to 22 settled it, with its difference gone from "Evidence and
Revisit"; the two Substrait requirements say what the code builds.

Non-goals: any change of code or of a test's behaviour; the rows held by the other admitted Changes;
the release of 0.5.0.

## Decisions

### 1. One dated line per record, and the ruling says the ideal

Each amended record gets one line in its own change table, `Amended`, dated the day of the commit,
whose summary names what changed; its front matter's `decision_changed` takes that date where a rule
changes, and `record_reviewed` in every case. The text of the Decision says the ideal in the
present tense, and a sentence of "Evidence and Revisit" that stated the difference leaves it, or
states the fact that holds now. A record that several units and decisions touch is edited once, in
one pass, with one line. A rule that is withdrawn is struck from the Decision and named in that line;
the record does not keep the old rule as history, which Git holds.

Compared: a new record that supersedes each old one. It would leave 35 records in force beside their
successors and double what a reader must read; the records are amended in place, as their own change
tables have been since 2026-01.

### 2. The second reader is the inventory

The 42 rows judged for the code without a second reader were checked by the three readers, each of
whom read the code itself and not the judgment's notes. A row that held is amended as judged. The two
that did not hold are handled as follows: DR-0007:211 drops the qualifier and names the third place
that emits the event (`injector/resolution.py`); the U18 rule waits for the owner (Decision 5).

### 3. The lines the repairs left stale join this Change

They are of the same kind as the study's rows: a record in force that says what the code no longer
does. Each lives in a record that this Change edits anyway, so one more sentence in the same pass
keeps the rule that a record is amended once. A line that names a removed file, a removed test or a
count is corrected to the current one or leaves.

### 4. The two Substrait requirements

`pipeline-ir` "Substrait-Based Logical Query IR" is removed whole: it describes target design, and
DR-0037 keeps one dated line that says so and where a Substrait payload would join (the query IR's
format label, item 24). `ir-governance` "Substrait Logical Boundary" keeps its name and is restated
to what the code builds: the target architecture contract of `di_effect_data.platform` declares
Substrait as a logical query artifact and DolphinDB execution as DolphinDB-native artifacts, and its
validation reports a target that declares otherwise (`target_architecture.py`, with its test). Its
scenario no longer speaks of a Substrait payload that a relational step emits, which nothing builds.
Removing the requirement whole was the alternative; decision 8 keeps what the code builds, so it
stays.

### 5. U18's placement rule goes back to the owner

The rule that DR-0040 and DR-0041 are to state places the bindings to databases, object stores,
caches and brokers in `di-effect-adapters`. The PostgreSQL and Redis checkpoint stores and the
Delta Lake binding of `di-effect-data` are consumers that the check of 2026-11-28 did not name, and
the boundary of that judgment sends them to the owner before the rule is written. The two checkpoint
stores load no vendor module: the PostgreSQL store runs its statements through the DB-API helpers of
`di_effect_adapters.database.sql`, and the Redis store takes the client that its caller passes. Read
as "a binding is the code that loads a vendor client or opens the connection", the rule keeps them in
`di-effect-data` with no code moved; read as decision 10 words it, they move. So this Change lands
without DR-0040 and DR-0041. Their amendment, every row of theirs that the proposal lists included,
waits with the second entry of U18 (the connectors of `di-effect-data`), which the proposal of
`ruling-and-code-repairs` holds; the Change that settles that entry amends both records once, after
the owner's answer.

### 6. Where a resilience pattern would join

DR-0036 says, as decision 22 words it, that the core holds no resilience pattern until a consumer
needs one, and where one would join: the package of its first consumer, as the HTTP source of
`di-effect-data` keeps its own retry; one that a second package needs is placed by its own design,
under the record's placement criteria. The record names one place, not three. Where `policy` stands
in the core's scope is DR-0041's, which waits with U18 (Decision 5).

### 7. Lines that follow `tooling-core-runtime-convergence`

DR-0035, DR-0037 and DR-0041 cite requirements that the active Change removes by its deltas. They
are amended now to the state after that Change's archive and cite its delta by name, so that they
are not edited a second time when 0.5.0 is released.

## Who Relies On What Changes

Readers of the records and of the two specs. No code reads a record; `docs-registry`,
`markdown-links`, `markdown-lint`, `prose` and `source-format` read them, and the `openspec` gate reads
the deltas. The tests that pinned a record's words pinned DR-0009's registry through `test_types.py`,
which group C deleted; no test reads the amended lines.

## Files Shared With Other Changes

`tooling-core-runtime-convergence` holds deltas on `ir-governance` and `pipeline-ir`; its
`ir-governance` delta removes the Rust hashing requirement, and this Change's delta touches only
"Substrait Logical Boundary". `CHANGELOG.md` is shared with its task 7.3.

## Risks / Trade-offs

- A reader's proposed text can carry its own mistake. Each record's diff is read against the code by
  the independent review before the commit.
- Amending DR-0035, DR-0037 and DR-0041 to the state after the convergence Change reads ahead of the
  accepted specs until 0.5.0 is released; each sentence names the delta, so a reader can tell.
- DR-0040 and DR-0041 keep their stale rows until the second entry of U18 is settled, and a reader
  of either record can be misled meanwhile; the study lists each of those rows.

## Migration Plan

None: no behaviour changes.

## Open Questions

- U18's placement rule (Decision 5), with the owner.

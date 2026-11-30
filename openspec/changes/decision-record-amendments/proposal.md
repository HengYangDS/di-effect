# Proposal: Amend The Rulings Whose Words No Longer Fit The Ideal

## Why

The study `docs/research/ruling-and-code-differences.md` classed on 2026-11-16 the 159 places where a
decision record states that the code does not do what the record rules. For 85 rows in 25 units its
proposal was that the record gives way: the code's behaviour is deliberate, tested or ruled by a later
record, and the words of the ruling are stale or name an object that has left.

A record in force that says something false costs every reader. And 136 of the 159 rows sit in the
section "Evidence and Revisit" of their record: the record already states the difference, and does not
say which side gives way. Amending the ruling ends that.

On 2026-11-28 the owner admitted this Change on one condition: that the rows be judged again, one by one,
by which side is the ideal terminal state, and not by the code's behaviour being deliberate and tested.
The maintainer judged the 85 rows, with those of U17 and U19, and the owner admitted the result. For 52
rows the code is the ideal, and the record is amended. For 3 the difference is gone. For 32 the code
changes too: they are items of `ruling-and-code-repairs`, and their records are amended once, after those
items land. The page `docs/research/ruling-and-code-differences/decisions.md` holds the judgment, its
check, its items and decisions 1 to 13, and `decisions-14-to-22.md` beside it decisions 14 to 22; the
decision and item numbers below are theirs.

Six units reverse or withdraw a rule. They were decided on 2026-11-17, each for the code, and judged
again on 2026-11-28 (decision 22):

- DR-0009 rejects the type-parameter syntax of Python 3.12, which the code uses, and bounds the error
  type that the code leaves unbound; DR-0023 repeats the bound. The type-variable registry that DR-0009
  rules leaves the code too (U32, item 6).
- DR-0020 rules an extension index, a compatibility matrix and separately versioned packages, where nine
  packages ship on one release train; the version floors between them are derived when a package is built
  (U33, item 18).
- DR-0036 places resilience in a performance package. The core holds nine resilience patterns that
  nothing uses, and they leave: the core holds none until a consumer needs one (U34, items 1 and 13).
- DR-0037 calls the IR the execution path, where it is the canonical record of the spec, emitted at every
  compile; the typed IR path of the core leaves (U35, item 4).
- DR-0041 rules a kernel skeleton and four stratum names that the product does not have. It is to state
  the core's scope instead, and the core's configuration module folds into `di-effect-stdlib` (U36, item
  11).
- DR-0022 gives choice an identity element that it lacks (U37).

Two accepted requirements named a departed object: `package-isolation` "Worker-Fabric Concepts Live In
Worker-Owned Namespaces" asks for Temporal helpers under a namespace that does not exist, and a scenario
of `layer-direction` "Governed Runtime Capabilities Use Canonical Owners Directly" named `to_thread`. The
Change `tooling-core-runtime-convergence` took both on 2026-11-17 by two deltas (decision 2), so they are
no work of this Change; the scenario's bridge follows item 10.

It comes last of the five admitted Changes, after the repairs whose records it amends, in the order that
the maintainer proposed and the owner admitted on 2026-11-28 (decision 21). It gains its requirements,
design and tasks when its work begins.

## What Changes

The unit numbers are the study's; each unit names its rows there.

- The records of units U38 to U55 are amended to say what the ideal is: for a row judged for the code,
  what the code does; for a row of an item, what the item made the code do. Each amendment is a dated
  line in the record's own change table, and the difference leaves the record's section "Evidence and
  Revisit". Where the judgment of 2026-11-28 replaced the study's wording, the record takes the
  judgment's:
  - U39: DR-0023 and DR-0028 exclude the framework errors from capture, in place of a list of eight types
    (item 20).
  - U40: the scope is frozen; DR-0001 refers to DR-0012; the teardown rule is the one of item 22.
  - U41: DR-0034 and DR-0035 state one source of strictness, edges as a set, and values normalized once
    (items 14, 15 and 16).
  - U42: DR-0007 keeps the depth rule and admits no private base (item 21).
  - U43: DR-0002 cites the contract `core-layers` and drops its own map of the layers (item 23).
  - U45: DR-0006 infers nothing from names, and its collector is one (item 17).
  - U46: DR-0008 reads TOML with `tomllib` (item 9).
  - U47: DR-0010 names `asyncio.to_thread`, and its diagram leaves (item 10).
  - U48: DR-0011 logs only a failure that the core contains (item 22).
  - U49: DR-0016 keys the global cache for transient providers only and says where another scope would
    join (item 19).
  - U51: DR-0021 keeps its ban on a hand-written parser general, not narrowed to the core (item 8),
    and drops its sentence that `load_env_file` keeps `load_env_file_fallback` beside it, a function
    that group C removes.
  - U52: DR-0026 loses its rules for a fast and a binary path, and its appendix (items 2 and 3).
  - U53: DR-0027 names the module that owns the event taxonomy, keeps no table of it and no rule for a
    global channel (items 3 and 12).
  - U54: DR-0029 names `pyrsistent` alone.
  - U55: DR-0031 refers to DR-0030.
- The six units U32 to U37 are amended as decision 22 now says: DR-0009 accepts the type-parameter
  syntax, withdraws the type-variable registry and its rule of one shared binding, and lets variance be
  inferred, and DR-0009 and DR-0023 say that the error type is unbound (U32); the extension index, the
  compatibility matrix and the separate versions leave DR-0020 (U33); DR-0036 says that the core holds no
  resilience pattern until a consumer needs one, and where one would join, its class matrix names the
  owning subpackages, its acceptance steps 1 and 2 are struck, and its appendix leaves (U34); DR-0037
  keeps "all IR work is extension-level", calls the IR the record of the spec emitted at every compile,
  names the stored mapping as the one pipeline IR form, and gives the audit envelope the keys that
  `pipeline-ir` "Mandatory Audit Envelope" names once group D has restated it (U35, U10); the kernel
  skeleton and the four stratum names of DR-0041 are withdrawn, and DR-0041 states the core's scope and
  places `policy` (U36); choice has no identity element in DR-0022 (U37).
- U33, U36 and U38 are amended in one pass that cites `packages/README.md` and the contract
  `product-layers`: the track and role columns leave DR-0040 and DR-0041, the kernel grammar leaves
  `packages/README.md` and the name `Chronicle` three docstrings of the core, DR-0020 no longer says that
  a guide holds a matrix, and its assumption on entry points cites the CLI package.
- U31: DR-0035 loses its sentences on Temporal, Chronicle and Argo; DR-0040 restates its machine
  invariant as the workspace glob and the import contracts, rather than dropping it; DR-0041 loses the
  risk row that the open row of U31 names.
- DR-0031 keeps its rule against a facade layer without an exception, once `DiContext` and `di.use` have
  left (U19, item 5, decision 7).
- `pipeline-ir` "Substrait-Based Logical Query IR" leaves the accepted requirements as target design, by
  a delta, and DR-0037 keeps one dated line that says so. The same delta reads `ir-governance` "Substrait
  Logical Boundary" against the code: what it does not build leaves it the same way (U17, decision 8).
  `data-platform` "Generic Multi-Source Fusion and Substrait Support" is restated by group D of
  `ruling-and-code-repairs`, which removes its sentence on IR-first execution with item 4.
- DR-0040 and DR-0041 state the placement rule for backend bindings: `di-effect-adapters` holds the
  bindings to databases, object stores, caches and brokers, and a domain package the client of the
  service that its domain is about (U18, decision 10). DR-0041's list of provider-named modules outside
  `di-effect-adapters` loses `di_effect_orchestration.stream`; group D moves that module's broker
  clients there. DR-0036 loses the two timeout limits (decision 6).
- The records that a decision names say what was decided, each amended once and after the repair that the
  decision names: the hook invariant in DR-0011, DR-0027 and DR-0028 (decision 1), and in DR-0027 the
  manager on which a plugin is registered (decision 16); the nested Result and the argument mistakes in
  DR-0004, and in DR-0001 the exception with which `RetentionPolicy` rejects a bound (decision 4); the
  codes and the public category of the limit errors in DR-0007 (decision 5, item 21); in DR-0034,
  and in DR-0035 and DR-0037 where they call the appendix guide a mirror or an owner of the metadata
  keys, that the registry is the reference and no page mirrors it (decision 19); the three fields of
  `Computation` in DR-0002 and DR-0003 (decision 17).
- The conditions that nothing meets leave their records: the benchmark conditions of DR-0022 and
  DR-0023 (U24, decision 13) and the telemetry condition of DR-0025 (U22, decision 9).
- DR-0002 names the import contract `core-layers`, which the Change `tooling-core-runtime-convergence`
  adds for the direction between the five layers (U43, decision 3). DR-0044 names that contract
  already: it was amended with the file.
- DR-0040 and DR-0041 are not amended here: their placement rule found consumers that the check of
  2026-11-28 did not name, so their amendment waits with the second entry of U18 (design, Decision
  5).
- No behaviour changes in this Change: what a row's ideal asks of the code, `ruling-and-code-repairs`
  does first. A test changes only where it pins the words of a record.

Out of scope: any change of code, which `ruling-and-code-repairs` holds, with the requirements that
change with it; and the rows held by the three other admitted Changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: the requirement "Substrait-Based Logical Query IR" is removed as target design.
- `ir-governance`: the requirement "Substrait Logical Boundary" is restated to what the code builds:
  the target architecture contract declares Substrait logical and DolphinDB execution native. The
  requirement of `data-platform` that carried Substrait in its heading was restated by group D of
  `ruling-and-code-repairs`.

## Impact

- Behaviour: none.
- Documents: the decision records that units U31 to U55, the items and the decisions name; three
  docstrings of the core and `packages/README.md`; and the capabilities above.
- Open for the owner: any decision that the owner overturns.
- Order: a unit whose rows also sit in `ruling-and-code-repairs` is amended after the item or the unit
  there has landed, so that a record is amended once.
- Not checked twice: the 42 rows judged for the code that no second reader checked on 2026-11-28 are
  checked by a reader before their records are amended.
- Records: the study holds every row with its record line, its check, its class and the reason; its page
  of decisions holds what was decided, what was judged again and what each was checked against.

Owner: the repository owner. Next action: its requirements, design and tasks, after the repair groups
whose records it amends have landed. Read again: when its work begins.

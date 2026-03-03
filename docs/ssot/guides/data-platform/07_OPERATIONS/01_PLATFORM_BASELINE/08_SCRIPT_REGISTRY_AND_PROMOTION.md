# Script Registry and Promotion

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Allow analysts to submit `.sql` and `.dos` while keeping app code minimal and policies
> centralized.

Key takeaways:

- Scripts are immutable artifacts with hashes.
- Promotion gates are policy-driven and environment-specific.
- Pipelines reference scripts by id/path, not inline content.

Model:

- Scripts are immutable artifacts stored in a registry (repo or service).
- Pipelines reference script ids/paths; the script registry stores hashes (`script.hash`) for audit
  and rollback.
- Execution resolves scripts via `SqlExecutor` or `DolphinDbClient` with platform-owned credentials.

## Script Registry Fields - Out-of-Band

| Field           | Type              | Purpose          | Notes                |
| --------------- | ----------------- | ---------------- | -------------------- |
| `script.id`     | str               | Stable reference | Used by pipelines    |
| `script.path`   | str               | Location         | Repo or object store |
| `script.hash`   | str               | Integrity        | Validate at run time |
| `script.owner`  | str               | Ownership        | Audit and review     |
| `script.params` | Dict[str, object] | Inputs schema    | Validate bindings    |
| `script.reads`  | List[str]         | Lineage inputs   | Catalog link         |
| `script.writes` | List[str]         | Lineage outputs  | Catalog link         |

Implementation anchor (minimal):

- `di_effect_data.script_registry` provides `ScriptArtifact`, `ScriptRegistry`, and SHA-256 helpers.

```python
from di_effect_data.script_registry import ScriptArtifact
from di_effect_data.script_registry import ScriptRegistry
from di_effect_data.script_registry import compute_hash_path

artifact = ScriptArtifact(
    script_id="orders_extract",
    path="res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
    hash=compute_hash_path(
        "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1"
    ),
    owner="data-platform",
)
registry = ScriptRegistry([artifact])
```

### Resource Packs (Unified Scripts)

- Scripts live under `resources/packs/<pack>/scripts/...` and are addressed via `res://` URIs.
- Pipelines can reference resource URIs directly (e.g.,
  `res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1`).
- The registry at `resources/registry/resources.json` maps URIs to immutable `sha256:` content ids.
- Release locks in `resources/locks/release.lock.json` pin hashes for reproducible runs.
- External or partner packs are added via `resources/pack-sources.toml` or `DI_EFFECT_PACKS_ROOTS`.
  Absolute paths are allowed and preferred for cross-repo integration.

### Promotion Stages - Submit -> Prod

| Stage  | Owner       | Inputs                               | Gates                                                                         | Output        |
| ------ | ----------- | ------------------------------------ | ----------------------------------------------------------------------------- | ------------- |
| Submit | Analyst     | `.sql`/`.dos` + params schema        | lint (SQL/DOS), param schema                                                  | script hash   |
| Review | Platform    | script metadata                      | secret scan, allowed functions, resource limits, lineage map, quality profile | approved tag  |
| Dev    | Developer   | branch or tagged script + dev config | dry-run on sampled data, unit tests                                           | dev results   |
| Test   | QA/Platform | tagged script + test config          | integration, quality, lineage                                                 | promotion tag |
| Prod   | Platform    | promotion tag + prod config          | approvals, SLA checks                                                         | deployment    |

Rules:

- Pin `release.version` and script hashes per release.
- Use YAML or typed config for env-specific `source.*`/`sink.*` and resources.
- Orchestrators deploy immutable tags; rollbacks re-point to the prior release.

Notes:

- Pipeline graph is unchanged across stages; only script tags and config differ.
- Script bodies are versioned; pipeline code never embeds SQL or DOS.
- Execution policies remain adapter-owned.
- `release.version` pins script hashes for deterministic replay.
- Sequence: Submit -> Review -> Dev -> Test -> Prod.

### Script Promotion Flow - Mermaid

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 30, "padding": 4, "rankSpacing": 36}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph S1["Submit + Review"]
 direction LR
 A["Analyst Submit"]
 B["Registry lint"]
 A --> B
 end
 subgraph S2["Dev + Test"]
 direction LR
 C["Dev Run Sample"]
 D["Test Run Full"]
 C --> D
 end
 subgraph S3["Release"]
 direction LR
 E["Approve + Tag"]
 F["Prod Deploy"]
 E --> F
 end

 B --> C
 D --> E

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 class A,B,C,D,E,F step
```

Notes:

- The pipeline graph stays unchanged.
- Only script tags and config values move between environments.

### Repo Split and CI Gates

| Repo            | Contents                      | CI Gates                             | Output            |
| --------------- | ----------------------------- | ------------------------------------ | ----------------- |
| `scripts-repo`  | `.sql`, `.dos`, params schema | lint, scan, unit SQL tests           | script tag + hash |
| `pipeline-repo` | DSL code, adapters, policies  | type check, policy lint, integration | pipeline release  |

Directory hints:

```text
scripts-repo/
 sql/
 ddb/
 schemas/
pipeline-repo/
 pipelines/
 adapters/
 policies/
 conf/
```

Notes:

- CI in `pipeline-repo` validates script hashes and required params.
- Prod deploy requires matching script tag and pipeline `release.version`.

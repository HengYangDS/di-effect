# Testing di-effect Examples

## Test Categories

### Category 1: Core Examples (No Extra Dependencies)

These examples only require `di-effect-core` and can be tested immediately:

**Contracts Layer:**
- ✅ `contracts/result/basics.py`
- ✅ `contracts/result/composition.py`
- ✅ `contracts/injector/registration.py`
- ✅ `contracts/injector/scopes.py`
- ✅ `contracts/effect/basics.py`
- ✅ `contracts/computation/basics.py`

**Quickstart:**
- ✅ `quickstart/basic_di.py`
- ✅ `quickstart/result_handling.py`
- ✅ `quickstart/scoped_services.py`
- ✅ `quickstart/effect_composition.py`
- ✅ `quickstart/real_world_example.py`

**Tools - Patterns:**
- ✅ `tools/patterns/factory_pattern.py`

**Total: 12 examples** - ✅ All passing

### Category 2: Tools Examples (Require Additional Packages)

**tools/data/** - Requires `di-effect-data`:
- ✅ `tools/data/pipeline_spec.py`
- ✅ `tools/data/pipeline_mermaid.py`

**tools/io/** - Requires `di-effect-dataframe`:
- ✅ `tools/io/dataframe_io_basic.py`

**tools/connectors/** - Requires `di-effect-db` + `di-effect-stream`:
- ✅ `tools/connectors/database_and_stream.py`

**Total: 4 examples** - ✅ All passing

### Category 3: Solutions Examples (Require Multiple Packages)

**solutions/web_services/** - Requires `di-effect-web`:
- ✅ `solutions/web_services/wsgi_service.py`

**solutions/data_platform/** - Requires `di-effect-dataeng` + others:
- ✅ `solutions/data_platform/cdc/*.py` (2 files)
- ✅ `solutions/data_platform/e2e/*.py` (1 file)
- ✅ `solutions/data_platform/fusion/*.py` (3 files)
- ✅ `solutions/data_platform/governance/*.py` (3 files)
- ✅ `solutions/data_platform/ingestion/*.py` (6 files)
- ✅ `solutions/data_platform/scenarios/*.py` (3 files)
- ✅ `solutions/data_platform/stages/*.py` (5 files)

**Total: 24 examples** (23 importable PoC + 1 runnable) - ✅ All passing

## Running Examples

### Core Examples (No Extra Dependencies)

```bash
# Install core package
pip install -e packages/di-effect-core

# Run individual examples
python -m examples.contracts.result.basics
python -m examples.contracts.injector.registration
python -m examples.quickstart.basic_di
```

### Examples Requiring Additional Packages

Install required packages:
```bash
pip install -e packages/di-effect-data        # For tools/data/
pip install -e packages/di-effect-dataframe   # For tools/io/
pip install -e packages/di-effect-db          # For tools/connectors/
pip install -e packages/di-effect-web         # For solutions/web_services/
```

Run examples:
```bash
python -m examples.tools.data.pipeline_spec
python -m examples.tools.io.dataframe_io_basic
python -m examples.solutions.web_services.wsgi_service
```

## Notes

- **Core examples** (contracts + quickstart): No extra dependencies required
- **Tools examples**: Require specific di-effect extension packages
- **Solutions examples**: Many are PoC (Proof of Concept) for real-world scenarios
- Some examples may require external services (databases, Kafka, DataHub, etc.)

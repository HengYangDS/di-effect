# Installation Guide - di-effect v0.3.0

- **Target Network**: CFI Internal Network
- **Git Repository**: ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git
- **GitLab**: http://192.168.64.101:18086/cfi-data-foundation/di-effect
- **Version**: v0.3.0
- **Release Date**: 2026-02-20

______________________________________________________________________

## Prerequisites

### System Requirements

- **Python**: 3.6 - 3.13 (3.12 recommended for development)
- **Git**: For cloning repository
- **SSH Access**: To CFI GitLab (192.168.64.101:1122)
- **Network**: CFI internal network access

### Verify Prerequisites

```bash
# Check Python version
python --version  # Should be 3.6+

# Check Git access
ssh -T git@192.168.64.101 -p 1122

# Check pip
pip --version
```

______________________________________________________________________

## Installation Methods

### Method 1: Git Reference Install (Recommended)

**Pros**:

- ✅ No repository cloning needed
- ✅ Automatic dependency resolution
- ✅ Easy version pinning
- ✅ Standard pip workflow

**Cons**:

- ⚠️ Requires SSH access for each install
- ⚠️ Full repo download for each package

#### Install Core Package

```bash
pip install git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core
```

#### Install Multiple Packages

```bash
# Core + Data + Web
pip install \
  git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core \
  git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-data \
  git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-web
```

#### requirements.txt Format

```txt
# requirements.txt
di-effect-core @ git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core
di-effect-data @ git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-data
di-effect-web @ git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-web
```

Install from requirements:

```bash
pip install -r requirements.txt
```

### Method 2: Clone + Editable Install (Development)

**Pros**:

- ✅ Full source code access
- ✅ Easy local modifications
- ✅ Fast re-installs
- ✅ Single repository clone

**Cons**:

- ⚠️ Requires more disk space
- ⚠️ Manual updates needed

#### Clone Repository

```bash
git clone ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git
cd di-effect
git checkout v0.3.0
```

#### Install Packages (Editable Mode)

```bash
# Install core
pip install -e packages/di-effect-core

# Install multiple packages
pip install -e packages/di-effect-core \
            -e packages/di-effect-data \
            -e packages/di-effect-web
```

#### Update to Latest

```bash
cd di-effect
git fetch origin
git checkout v0.3.1  # or latest tag
```

### Method 3: Internal PyPI (If Configured)

**Pros**:

- ✅ Fastest installation
- ✅ Standard pip workflow
- ✅ Caching benefits

**Cons**:

- ⚠️ Requires internal PyPI server setup

#### Configure Internal PyPI

Edit `~/.pip/pip.conf` (Linux/Mac) or `%APPDATA%\pip\pip.ini` (Windows):

```ini
[global]
index-url = http://pypi.internal.cfi/simple/
trusted-host = pypi.internal.cfi
```

#### Install Packages

```bash
pip install di-effect-core==0.3.0
pip install di-effect-data==0.3.0
```

**Note**: Check with your DevOps team if internal PyPI is available.

### Method 4: Local Wheel Install (Offline)

**Pros**:

- ✅ Works offline
- ✅ Fastest install
- ✅ No network dependency

**Cons**:

- ⚠️ Manual wheel distribution
- ⚠️ Version management overhead

#### Download Wheels

From GitLab Release page or shared directory:

```
di_effect_core-0.3.0-py3-none-any.whl
di_effect_data-0.3.0-py3-none-any.whl
...
```

#### Install from Local Wheels

```bash
pip install di_effect_core-0.3.0-py3-none-any.whl
```

Or use `--find-links`:

```bash
pip install --find-links=/path/to/wheels/ di-effect-core==0.3.0
```

______________________________________________________________________

## Package Selection Guide

### Core Packages (Always Install)

```bash
di-effect-core      # Core runtime (required)
di-effect-compat    # Python version compatibility (auto-installed as dependency)
```

### Common Extensions

```bash
di-effect-stdlib    # Utilities (config, logging, casting)
di-effect-data      # Pipeline DSL + metadata
di-effect-test      # Testing utilities
```

### Integration Packages (As Needed)

```bash
di-effect-web       # Web frameworks (Flask, FastAPI)
di-effect-db        # Database connectors (Postgres, MySQL, etc.)
di-effect-cloud     # Cloud providers (AWS boto3)
di-effect-stream    # Messaging (Kafka, RabbitMQ)
```

### Advanced Packages (Optional)

```bash
di-effect-dataeng   # Data engineering
di-effect-ai        # AI integrations (LangChain, OpenAI)
di-effect-observability  # Monitoring (OpenTelemetry)
```

See [ssot/planning/00/01_ECOSYSTEM_PLAN.md](ssot/planning/00/01_ECOSYSTEM_PLAN.md)
for complete package list.

______________________________________________________________________

## Verification

### Verify Installation

```bash
python -c "from di_effect_core import Injector, Result; print('✅ di-effect-core installed')"
```

### Check Version

```bash
python -c "import di_effect_core; print(di_effect_core.__version__)"
# Expected output: 0.3.0
```

### Run Basic Example

```python
from di_effect_core import Injector
from di_effect_core.markers import Inject

class ServiceA:
    def greet(self):
        return "Hello from ServiceA"

class ServiceB:
    def __init__(self, a: Inject[ServiceA]):
        self.a = a

    def message(self):
        return f"ServiceB says: {self.a.greet()}"

# Create and use
injector = Injector()
injector.register(ServiceA)
injector.register(ServiceB)

service_b = injector.resolve(ServiceB)
print(service_b.message())
# Expected: ServiceB says: Hello from ServiceA
```

______________________________________________________________________

## Troubleshooting

### SSH Access Issues

**Problem**: `Permission denied (publickey)`
**Solution**:

1. Verify SSH key is added to GitLab
1. Test connection: `ssh -T git@192.168.64.101 -p 1122`
1. Contact DevOps for access

### Version Mismatch

**Problem**: Wrong Python version installed
**Solution**:

```bash
# Check available Python versions
python3.12 --version

# Use specific version
python3.12 -m pip install ...
```

### Dependency Conflicts

**Problem**: Package version conflicts
**Solution**:

```bash
# Use virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate  # Windows

pip install di-effect-core
```

### Network Timeout

**Problem**: `Connection timeout` during git install
**Solution**:

1. Check VPN connection
1. Verify network access to 192.168.64.101
1. Use Method 2 (clone + install) instead

### Import Errors

**Problem**: `ModuleNotFoundError: No module named 'di_effect_core'`
**Solution**:

1. Verify installation: `pip list | grep di-effect`
1. Check Python path: `python -c "import sys; print(sys.path)"`
1. Reinstall package

______________________________________________________________________

## Virtual Environment Setup

### Using venv (Built-in)

```bash
# Create environment
python -m venv di-effect-env

# Activate
source di-effect-env/bin/activate  # Linux/Mac
di-effect-env\Scripts\activate     # Windows

# Install packages
pip install git+ssh://...
```

### Using conda

```bash
# Create environment
conda create -n di-effect python=3.12

# Activate
conda activate di-effect

# Install packages
pip install git+ssh://...
```

______________________________________________________________________

## Next Steps

After installation:

1. **Quick Start**: Read [QUICKSTART.md](QUICKSTART.md)
1. **Examples**: Explore [../examples/](../examples/README.md) directory
1. **Architecture**: Review [ARCHITECTURE.md](ARCHITECTURE.md)
1. **API Docs**: See [README.md](README.md) for detailed documentation

______________________________________________________________________

## Support

- **GitLab Issues**: http://192.168.64.101:18086/cfi-data-foundation/di-effect/-/issues
- **Documentation**: [ssot/README.md](ssot/README.md)
- **Migration Guide**: [ssot/guides/usage/02_MIGRATION_GUIDE.md](ssot/guides/usage/02_MIGRATION_GUIDE.md)

______________________________________________________________________

## Version History

- **v0.3.0** (2026-02-20): Complete ecosystem refactor (current)
- See [release/CHANGELOG.md](release/CHANGELOG.md) for full history
- See [release/RELEASE_NOTES_v0.3.0.md](release/RELEASE_NOTES_v0.3.0.md) for details

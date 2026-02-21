# Contributing Examples to di-effect

**Guidelines for creating, improving, and maintaining examples**

## 🎯 Purpose of This Guide

This document helps contributors create high-quality examples that:

- Follow consistent structure and style
- Maintain documentation excellence
- Serve different learning levels
- Integrate with existing materials

______________________________________________________________________

## 📋 Example Contribution Checklist

Before submitting a new example:

- [ ] **Structure**: Follows template layout (see below)
- [ ] **Docstring**: Module docstring with all required sections
- [ ] **Runnable**: Executes with `python -m examples.path.to.file`
- [ ] **Self-contained**: Minimal external dependencies
- [ ] **Documented**: Inline comments for complex logic
- [ ] **Tested**: Works as described
- [ ] **Categorized**: Fits into existing directory structure
- [ ] **Cross-referenced**: Added to INDEX.md
- [ ] **README updated**: Listed in appropriate README
- [ ] **Type hints**: Complete type annotations
- [ ] **Guidelines compliant**: Follows guidelines.md

______________________________________________________________________

## 📐 Example Template

### File Structure

```python
"""[Category] Layer: [Contract/Tool/Solution] - [Brief Description].

Architecture Layer: [Contracts/Tools/Solutions]
[Optional] Contract: [Contract Name] - [Description]
Reference: [ADR number or concept reference]

Run: python -m examples.[path.to.this.file]
"""

# ============================================================================
# Imports
# ============================================================================

# Standard library imports first
import os
from pathlib import Path
from typing import Optional

# Third-party imports (if any)

# di-effect imports grouped by package
from di_effect_core.injector.core import Injector
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Configuration / Constants
# ============================================================================

DEFAULT_TIMEOUT = 30
MAX_RETRIES = 3

# ============================================================================
# Domain Types (if applicable)
# ============================================================================

class Config:
    """Configuration for the example."""
    pass

# ============================================================================
# Core Implementation
# ============================================================================

def example_function() -> Result[str, int]:
    """Brief description.

    Detailed explanation of what this function does and why.

    Args:
        param1: Description of parameter

    Returns:
        Description of return value

    Example:
        >>> result = example_function()
        >>> result.is_success()
        True
    """
    pass

# ============================================================================
# Main
# ============================================================================

def main() -> None:
    """Demonstrate [concept being taught]."""
    print('=' * 70)
    print('[Category]: [Title]')
    print('=' * 70)
    print()

    # Example 1: [Description]
    print('Example 1: [Title]')
    # Implementation
    print()

    # Example 2: [Description]
    print('Example 2: [Title]')
    # Implementation
    print()

    print('=' * 70)
    print('[OK] [Concept] demonstrated')
    print('=' * 70)


if __name__ == '__main__':
    main()


# ============================================================================
# Related Examples
# ============================================================================
# Next: [next_example.py] - [What to learn next]
# Prerequisites: [prerequisite.py] - [What to know first]
# See also: [related.ipynb] - [Related interactive tutorial]
# Pattern: [Pattern name] - [Brief description]
```

______________________________________________________________________

## 📝 Docstring Requirements

### Module Docstring (Required)

Every example file must start with:

```python
"""[Category]: [Contract/Tool/Solution] - [Brief Description].

Architecture Layer: [Contracts/Tools/Solutions]
Contract: [Optional - if applicable]
Reference: [ADR-XXX or concept reference]

Run: python -m examples.[module.path]
"""
```

**Example**:

```python
"""Contracts Layer: Result Contract - Basics.

Architecture Layer: Contracts (Core Runtime)
Contract: Result[E, T] - explicit error handling
Reference: ADR-023 (Error boundaries), Railway-oriented programming

Run: python -m examples.foundations.result_basics
"""
```

### Function Docstrings (Google Style)

```python
def function_name(param1: str, param2: int = 0) -> Result[str, dict]:
    """Brief one-line description.

    Detailed explanation spanning multiple lines if needed.
    Explain the why, not just the what.

    Args:
        param1: Description of parameter 1
        param2: Description of parameter 2 (default: 0)

    Returns:
        Description of return value. For Result types, describe
        both Success and Failure cases.

    Raises:
        ExceptionType: Only for platform exceptions (prefer Result[E,T])

    Example:
        >>> result = function_name("test", 42)
        >>> result.is_success()
        True
        >>> result.value
        {'status': 'ok'}
    """
```

______________________________________________________________________

## 🎓 Difficulty Classification

### 🟢 Beginner Examples

**Characteristics**:

- No prerequisites beyond Python basics
- Single concept focus
- Minimal dependencies
- Clear, commented code
- 50-150 lines (excluding main)
- Run time: \<1 second

**Target audience**: First-time users, new to DI/FP

**Examples**:

- `injector_basics.py`
- `result_basics.py`
- `effect_basics.py`

### 🟡 Intermediate Examples

**Characteristics**:

- Requires beginner knowledge
- Combines 2-3 concepts
- May have external dependencies
- Real-world scenarios
- 150-400 lines
- Run time: 1-5 seconds

**Target audience**: Users with foundation knowledge

**Examples**:

- `pipeline_steps.py`
- `cdc_to_pit.py`
- `multi_source_fusion.py`

### 🔴 Advanced Examples

**Characteristics**:

- Requires intermediate knowledge
- Complex real-world scenarios
- Multiple concepts combined
- External services (databases, etc.)
- 400-800 lines (target, not hard limit)
- Run time: 5-30 seconds

**Target audience**: Experienced users ready for production

**Examples**:

- `daily_factor_pipeline.py`
- `quality_lineage.py`
- `streaming.py`

⚠️ **Note**: Files >750 lines should be split (see guidelines.md)

______________________________________________________________________

## 📂 Directory Organization

### Where to Place Your Example

```
examples/
├── foundations/          # Core DI, Result, Effect patterns
├── dsl_and_pipelines/   # Pipeline DSL and composition
├── data_ingestion/      # Data source connectors
├── cdc_and_pit/         # CDC/PIT specific patterns
├── quant_scenarios/     # Quantitative finance use cases
├── data_fusion/         # Multi-source data integration
├── governance_and_quality/  # Data quality and lineage
├── orchestration/       # Airflow/Dagster integration
└── advanced_production/ # Production patterns
```

**Decision Guide**:

1. **Core patterns** (DI, Result, Effect) → `foundations/`
1. **Pipeline patterns** → `dsl_and_pipelines/`
1. **Data connectors** → `data_ingestion/`
1. **Domain-specific** (finance, etc.) → `quant_scenarios/`
1. **Advanced topics** → `advanced_production/`

______________________________________________________________________

## 🔗 Cross-Reference Integration

### 1. Add to INDEX.md

Update `examples/INDEX.md` in appropriate sections:

```markdown
### By Difficulty Level

#### 🟢 Beginner

| Example | Time | What You'll Learn | Run Command |
|---------|------|-------------------|-------------|
| **your_example.py** | 15min | Your description | `python -m examples.category.your_example` |
```

### 2. Update Category README

Add to category's README (e.g., `foundations/README.md`):

```markdown
### Phase X: [Category Name]

X. **`your_example.py`** - [Brief description]
   *Learn: [Key concepts]*
```

### 3. Add Related Examples Footer

At the end of your file:

```python
# ============================================================================
# Related Examples
# ============================================================================
# Next: next_example.py - What to learn next
# Prerequisites: prereq.py - What to know first
# See also: notebooks/quickstart/hello_di.ipynb - Interactive version
# Pattern: Pattern Name - Brief description
```

______________________________________________________________________

## ✅ Code Quality Standards

### Type Hints (Required)

```python
# ✅ Good
def process_data(input_data: list[dict], config: Config) -> Result[str, list[dict]]:
    pass

# ❌ Bad - missing type hints
def process_data(input_data, config):
    pass
```

### Error Handling (Use Result[E,T])

```python
# ✅ Good - explicit error channel
def divide(a: float, b: float) -> Result[str, float]:
    if b == 0:
        return Failure(error="Division by zero")
    return Success(value=a / b)

# ❌ Bad - hidden exception path
def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Division by zero")
    return a / b
```

### Print Statements for Pedagogy

```python
# ✅ Good - clear pedagogical output
print('Example 1: Basic dependency injection')
print(f'  Service type: {type(service).__name__}')
print(f'  Database injected: {service.db is not None}')
print()

# ❌ Bad - no context
print(service)
print(service.db)
```

### Constants vs Magic Numbers

```python
# ✅ Good
DEFAULT_TIMEOUT = 30
MAX_RETRIES = 3

def connect(timeout: int = DEFAULT_TIMEOUT):
    pass

# ❌ Bad
def connect(timeout: int = 30):  # Magic number
    pass
```

______________________________________________________________________

## 📊 Examples Naming Convention

### File Names

- Use snake_case: `multi_source_fusion.py`
- Be descriptive: `binlog_realtime.py` not `binlog.py`
- Avoid generic names: `advanced_pipeline.py` not `pipeline2.py`

### Function Names

- Use verb_noun pattern: `build_pipeline`, `validate_config`
- Be explicit: `normalize_cdc_events` not `normalize`
- Use positive names: `is_valid` not `is_not_invalid`

### Class Names

- Use PascalCase: `UserService`, `DatabaseConnection`
- Descriptive nouns: `ConfigurationManager` not `Manager`

______________________________________________________________________

## 🧪 Testing Your Example

### Manual Testing Checklist

- [ ] Runs without errors: `python -m examples.your.example`
- [ ] Output is readable and informative
- [ ] Completes in reasonable time (\<30s for advanced)
- [ ] No external dependencies required (or documented)
- [ ] Works on clean Python 3.11+ environment
- [ ] No hardcoded paths (use `Path(__file__).parent`)
- [ ] No secrets committed (use environment variables)

### Automated Testing (Optional)

Create corresponding test in `tests/examples/`:

```python
# tests/examples/test_your_example.py
def test_your_example_main():
    """Test example runs without errors."""
    from examples.your.category.your_example import main

    # Should not raise
    main()
```

______________________________________________________________________

## 📖 Documentation Standards

### Inline Comments

Use inline comments for:

- **Why** decisions, not **what** code does
- Non-obvious logic
- Performance optimizations
- Workarounds

```python
# ✅ Good - explains why
# Use SINGLETON scope to reuse expensive database connection
injector.register(DatabaseConnection, scope=Scope.SINGLETON)

# ❌ Bad - states the obvious
# Register database connection
injector.register(DatabaseConnection)
```

### Example Progression

Within a file, order examples by increasing complexity:

```python
def main() -> None:
    # Example 1: Simple case (foundation)
    print('Example 1: Basic usage')
    basic_result = simple_function()

    # Example 2: Add one concept
    print('Example 2: With error handling')
    result_with_error = function_with_validation()

    # Example 3: Combine concepts
    print('Example 3: Complete workflow')
    workflow_result = complex_workflow()
```

______________________________________________________________________

## 🎯 Common Pitfalls to Avoid

### ❌ Pitfall 1: Too Complex

**Problem**: Trying to teach everything in one example

**Solution**: Focus on one concept per file. Create multiple examples for complex topics.

```python
# ❌ Bad - teaches DI + Result + Effect + Pipeline in one file
def mega_example():
    pass

# ✅ Good - separate examples
# - injector_basics.py (DI only)
# - result_basics.py (Result only)
# - effect_basics.py (Effect only)
```

### ❌ Pitfall 2: Missing Context

**Problem**: Code without explanation

**Solution**: Add print statements explaining what's happening

```python
# ❌ Bad
service = injector.resolve(UserService)
user = service.get_user(123)

# ✅ Good
print('Resolving UserService from injector...')
service = injector.resolve(UserService)
print(f'✓ Service resolved: {type(service).__name__}')
print()

print('Fetching user with ID 123...')
user = service.get_user(123)
print(f'✓ User fetched: {user.name}')
```

### ❌ Pitfall 3: Inconsistent Style

**Problem**: Not following project conventions

**Solution**: Use existing examples as templates

```python
# ✅ Follow this pattern for all examples
print('=' * 70)
print('[Category]: [Title]')
print('=' * 70)
print()
# ... examples ...
print('=' * 70)
print('[OK] Concept demonstrated')
print('=' * 70)
```

______________________________________________________________________

## 🔄 Updating Existing Examples

### Making Improvements

When improving an existing example:

1. **Don't change the core concept** - keep original purpose
1. **Add, don't replace** - add new examples, keep old ones
1. **Update docstrings** - ensure documentation is current
1. **Test thoroughly** - verify no regressions
1. **Update cross-references** - if file moved/renamed

### Example Enhancement Checklist

- [ ] Original functionality preserved
- [ ] New examples added (if applicable)
- [ ] Docstrings updated
- [ ] Type hints complete
- [ ] Manual testing passed
- [ ] Cross-references updated
- [ ] INDEX.md updated
- [ ] README updated

______________________________________________________________________

## 📦 Submission Process

### 1. Fork and Branch

```bash
git checkout -b examples/your-example-name
```

### 2. Create Your Example

Follow all checklists and templates above.

### 3. Update Documentation

- Add to `INDEX.md`
- Update category README
- Add Related Examples footer
- Update main `examples/README.md` if adding new category

### 4. Self-Review Checklist

- [ ] Follows template structure
- [ ] Module docstring complete
- [ ] Google-style function docstrings
- [ ] Type hints on all functions
- [ ] Runnable: `python -m examples.path.to.file`
- [ ] Output is clear and pedagogical
- [ ] No magic numbers (constants used)
- [ ] No secrets in code
- [ ] Added to INDEX.md
- [ ] Category README updated
- [ ] Related Examples footer added
- [ ] Guidelines.md compliant
- [ ] English only (no Chinese)

### 5. Submit Pull Request

**PR Title**: `feat(examples): add [your example name]`

**PR Description Template**:

```markdown
______________________________________________________________________
## Summary
Brief description of the example

______________________________________________________________________
## Category
- [ ] foundations
- [ ] dsl_and_pipelines
- [ ] data_ingestion
- [ ] cdc_and_pit
- [ ] quant_scenarios
- [ ] data_fusion
- [ ] governance_and_quality
- [ ] orchestration
- [ ] advanced_production

______________________________________________________________________
## Difficulty
- [ ] 🟢 Beginner
- [ ] 🟡 Intermediate
- [ ] 🔴 Advanced

______________________________________________________________________
## What This Example Teaches
- Bullet points of key concepts

______________________________________________________________________
## Checklist
- [ ] Follows template structure
- [ ] Module docstring complete
- [ ] Function docstrings complete
- [ ] Type hints on all functions
- [ ] Manually tested
- [ ] Added to INDEX.md
- [ ] Category README updated
- [ ] Related Examples footer added
- [ ] English only

______________________________________________________________________
## Related Examples
- Prerequisites: [list]
- Next steps: [list]
```

______________________________________________________________________

## 🎓 Learning Resources for Contributors

Before contributing, review:

1. **Existing Examples**: Study `foundations/` directory
1. **Guidelines**: Read `guidelines.md`
1. **INDEX**: Review `examples/INDEX.md` for organization
1. **Quick Reference**: Check `REFERENCE.md` for patterns

______________________________________________________________________

## 🆘 Getting Help

### Questions About Contributing

- Check existing examples for patterns
- Review this CONTRIBUTING guide
- Open GitHub discussion with `examples` tag
- Ask in pull request comments

### Code Review Process

Expect feedback on:

- Structure and organization
- Documentation quality
- Code style and type hints
- Example clarity
- Educational value

______________________________________________________________________

## 🏆 Example Quality Standards

### Bronze (Minimum)

- ✅ Runnable without errors
- ✅ Basic docstring
- ✅ Type hints

### Silver (Target)

- ✅ All Bronze criteria
- ✅ Complete docstrings (Google style)
- ✅ Added to INDEX.md
- ✅ Clear pedagogical output
- ✅ Related Examples footer

### Gold (Excellence)

- ✅ All Silver criteria
- ✅ Multiple progressive examples
- ✅ Comprehensive inline comments
- ✅ Corresponds to notebook (if applicable)
- ✅ Real-world scenario

**Target**: All examples should be at least Silver level

______________________________________________________________________

## 📊 Contribution Recognition

Contributors who add high-quality examples will be:

- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Credited in example docstrings (for significant contributions)

______________________________________________________________________

## 📚 Additional Guidelines

### Performance Considerations

- Keep examples fast (\<30s even for advanced)
- Use small datasets for demonstrations
- Mock external services when possible
- Note: Performance is secondary to clarity

### External Dependencies

- Minimize external dependencies
- Use optional dependencies where possible
- Document required packages in docstring
- Provide mock implementations as fallback

### Platform Compatibility

- Test on Windows, macOS, Linux (if possible)
- Use `Path` from `pathlib` (not string paths)
- Avoid OS-specific commands
- Use `os.getenv()` for environment variables

______________________________________________________________________

## ✅ Final Checklist

Before submitting:

- [ ] Read this entire CONTRIBUTING guide
- [ ] Followed template structure
- [ ] Completed all docstrings
- [ ] Added type hints
- [ ] Tested manually
- [ ] Updated INDEX.md
- [ ] Updated category README
- [ ] Added Related Examples footer
- [ ] Verified all cross-references work
- [ ] Checked guidelines.md compliance
- [ ] English only (no Chinese)
- [ ] Self-reviewed code
- [ ] Ready for PR submission

**Thank you for contributing to di-effect examples! Your work helps developers worldwide learn better practices.**

**Last Updated**: 2026-02-21
**Maintainer**: di-effect team
**Questions**: Open GitHub discussion with `examples` tag

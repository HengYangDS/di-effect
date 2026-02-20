# di-effect CLI Plugin Example

This example shows how to register a CLI plugin with `di-effect` via entry points.

## Quick Start

1. Install the plugin:
   - `python -m pip install -e examples/cli_plugin`
2. Verify discovery:
   - `di-effect doctor plugins`
3. Run the plugin command:
   - `di-effect example hello --name codex`

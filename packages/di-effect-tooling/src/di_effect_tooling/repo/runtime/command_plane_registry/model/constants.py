"""Command-plane registry constants.

Responsibility: define canonical command-plane binding constants shared by registry models and builders.
Usage: import from command-plane registry metadata, projection, and runtime command construction.
Boundary: constants only; spec models and registry data live in sibling modules.
"""

# ============================================================================
# Types and Constants
# ============================================================================

BOOTSTRAP_ROOT_MODULE = 'repo_path_bootstrap'
DOCTOR_ROOT_MODULE = 'di_effect_cli.doctor'
COMMAND_PLANE_PUBLIC_ENTRYPOINT = 'di-effect'
COMMAND_PLANE_KIND_CALLABLE = 'callable'
COMMAND_PLANE_KIND_CYCLOPTS_APP = 'cyclopts_app'
COMMAND_PLANE_KIND_TYPER_APP = 'typer_app'

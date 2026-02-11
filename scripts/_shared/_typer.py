"""Shared typer import for repo scripts."""

try:
    import typer
except ImportError as exc:  # pragma: no cover - scripts should vendor typer
    raise SystemExit(
        'typer is required for repo CLI scripts. Install with "pip install typer" '
        'or "pip install -r requirements-dev.txt".'
    ) from exc

__all__ = ['typer']

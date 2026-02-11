"""Example Typer app for di-effect plugin discovery."""

import typer

app = typer.Typer(help='Example di-effect CLI plugin.')


@app.command()
def hello(name: str = 'world') -> None:
    """Emit a greeting."""
    typer.echo('hello {0}'.format(name))

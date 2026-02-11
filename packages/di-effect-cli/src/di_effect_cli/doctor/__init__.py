"""Doctor CLI package entrypoint."""

from di_effect_cli.doctor.app import _build_app

__all__ = [
    'main',
]


def main() -> None:
    app = _build_app()
    app()


if __name__ == '__main__':
    raise SystemExit(main())

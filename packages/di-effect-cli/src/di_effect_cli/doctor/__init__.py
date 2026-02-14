"""Doctor CLI package entrypoint."""

from di_effect_cli.doctor.app import _build_app

__all__ = []


def main() -> int:
    app = _build_app()
    app()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

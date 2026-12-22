"""PharmaQ console entry point."""

from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:
    from pharmaq.cli import main as cli_main

    return cli_main(argv)

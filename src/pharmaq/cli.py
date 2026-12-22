import argparse
import logging
import sys
from collections.abc import Sequence
from typing import Never

from pharmaq.application.errors import InvalidRequest, RunFailed
from pharmaq.application.run import RunRequest, RunService
from pharmaq.bootstrap import build_run_service


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Never:
        # argparse can echo private paths and unknown argument values.
        raise InvalidRequest("Invalid arguments. See pharmaq run --help.")


def _execute(request: RunRequest, service: RunService | None) -> tuple[str, ...]:
    try:
        return (service or build_run_service()).run(request)
    except (InvalidRequest, RunFailed):
        raise
    except Exception as exc:
        # Only the CLI translates unexpected defects into a public error.
        logging.getLogger(__name__).error("pipeline=sales reason=INTERNAL_ERROR")
        raise RunFailed("Unexpected internal error.") from exc


def main(
    argv: Sequence[str] | None = None, *, service: RunService | None = None
) -> int:
    parser = _Parser(prog="pharmaq", description="Run a PharmaQ pipeline.")
    commands = parser.add_subparsers(required=True)
    run = commands.add_parser("run", help="Run or preview sales", allow_abbrev=False)
    run.add_argument(
        "--pipeline", required=True, action="append", help="Pipeline name (sales)"
    )
    run.add_argument(
        "--file", required=True, action="append", help="Input file reference"
    )
    run.add_argument("--dry-run", action="store_true", help="Show stages without I/O")

    try:
        try:
            args = parser.parse_args(argv)
        except SystemExit:
            return 0  # Help exits normally. _Parser.error handles invalid arguments.
        if len(args.pipeline) > 1:
            raise InvalidRequest("Specify --pipeline only once.")
        if len(args.file) > 1:
            raise InvalidRequest("Specify --file only once.")
        request = RunRequest(args.pipeline[0], args.file[0], args.dry_run)
        stages = _execute(request, service)
    except InvalidRequest as exc:
        print(exc, file=sys.stderr)
        return 2
    except RunFailed as exc:
        print(exc, file=sys.stderr)
        return 1

    if not stages:
        print("Skipped sales: already completed")
        return 0
    label = "Planned" if request.dry_run else "Completed"
    print(f"{label} {request.pipeline}: {' -> '.join(stages)}")
    return 0

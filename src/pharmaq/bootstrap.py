from pharmaq.application.run import RunService


def build_run_service() -> RunService:
    # Preview only until the raw import adapters are wired in #29.
    return RunService({"discover": None, "select-report": None, "import-raw": None})

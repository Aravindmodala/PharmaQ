from pharmaq.application.run import SALES_STAGES, RunService


def build_run_service() -> RunService[object]:
    # Preview only until the raw import adapters are wired in #29.
    return RunService[object](dict.fromkeys(SALES_STAGES))

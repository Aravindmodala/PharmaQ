"""Application failures with messages safe for the CLI. Chain private causes."""


class InvalidRequest(ValueError):
    """The caller supplied invalid arguments."""


class RunFailed(RuntimeError):
    """The application could not complete a valid request."""


class StageConfigurationError(RunFailed):
    """The configured stages do not match the pipeline contract."""


class AdapterUnavailableError(RunFailed):
    """A required live adapter or unit of work is missing."""


class StageExecutionError(RunFailed):
    """An operational failure identified by a trusted stage and reason code."""

    code = "IO_FAILURE"

    def __init__(self, stage: str) -> None:
        self.stage = stage
        super().__init__(f"Stage failed: {stage} ({self.code})")


class StageTimeoutError(StageExecutionError):
    """An operation exceeded its time limit."""

    code = "TIMEOUT"

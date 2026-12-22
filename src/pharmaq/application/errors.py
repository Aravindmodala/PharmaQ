"""Fixed public failure descriptions. Keep private details in chained causes."""


class _PublicError(Exception):
    code: str
    public_message: str

    def __init__(self, *_private: object) -> None:
        super().__init__(type(self).public_message)


class InvalidRequest(_PublicError, ValueError):
    code = "INVALID_REQUEST"
    public_message = "Invalid arguments. See pharmaq run --help."


class DuplicatePipeline(InvalidRequest):
    code = "DUPLICATE_PIPELINE"
    public_message = "Specify --pipeline only once."


class DuplicateFile(InvalidRequest):
    code = "DUPLICATE_FILE"
    public_message = "Specify --file only once."


class UnsupportedPipeline(InvalidRequest):
    code = "UNSUPPORTED_PIPELINE"
    public_message = "Unsupported pipeline. Choose sales."


class InvalidSource(InvalidRequest):
    code = "INVALID_SOURCE"
    public_message = "Provide a valid file reference."


class RunFailed(_PublicError, RuntimeError):
    code = "RUN_FAILED"
    public_message = "Sales execution failed."


class StageConfigurationError(RunFailed):
    code = "INVALID_STAGE_CONFIGURATION"
    public_message = "Invalid sales stage configuration."


class AdapterUnavailableError(RunFailed):
    code = "ADAPTER_UNAVAILABLE"
    public_message = "Sales execution is unavailable. Use --dry-run."


class StageExecutionError(RunFailed):
    code = "IO_FAILURE"
    public_message = "A pipeline stage failed during input or output."

    def __init__(self, stage: str = "unknown") -> None:
        self.stage = stage
        super().__init__()


class StageTimeoutError(StageExecutionError):
    code = "TIMEOUT"
    public_message = "A pipeline stage timed out."


class InternalError(RunFailed):
    code = "INTERNAL_ERROR"
    public_message = "Unexpected internal error."

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from pharmaq.application.errors import (
    AdapterUnavailableError,
    InvalidRequest,
    RunFailed,
    StageConfigurationError,
    StageExecutionError,
    StageTimeoutError,
)
from pharmaq.application.ports.run import RunStage, SalesUnitOfWork

__all__ = ["SALES_STAGES", "InvalidRequest", "RunFailed", "RunRequest", "RunService"]

SALES_STAGES = ("discover", "select-report", "import-raw")


@dataclass(frozen=True)
class RunRequest:
    pipeline: str
    source: str
    dry_run: bool = False


class RunService[T]:
    def __init__(
        self,
        stages: Mapping[str, RunStage[T] | None],
        unit_of_work: SalesUnitOfWork[T] | None = None,
    ) -> None:
        self._stages = MappingProxyType(dict(stages))
        self._unit = unit_of_work

    def run(self, request: RunRequest) -> tuple[str, ...]:
        if request.pipeline != "sales":
            raise InvalidRequest("Unsupported pipeline. Choose sales.")
        if not request.source.strip() or "\x00" in request.source:
            raise InvalidRequest("Provide a valid file reference.")
        if self._stages.keys() != set(SALES_STAGES):
            raise StageConfigurationError("Invalid sales stage configuration.")
        if request.dry_run:
            return SALES_STAGES
        if self._unit is None or not all(map(callable, self._stages.values())):
            raise AdapterUnavailableError(
                "Sales execution is unavailable. Use --dry-run."
            )

        name = "claim"
        try:
            with self._unit.claim(request.source) as context:
                if context is None:
                    return ()
                for name in SALES_STAGES:
                    stage = self._stages[name]
                    assert stage is not None
                    stage(context)
                name = "commit"
        except OSError as exc:
            error = (
                StageTimeoutError(name)
                if isinstance(exc, TimeoutError)
                else StageExecutionError(name)
            )
            logging.getLogger(__name__).error(
                "pipeline=sales stage=%s reason=%s", error.stage, error.code
            )
            raise error from exc
        return SALES_STAGES

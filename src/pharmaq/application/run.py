import logging
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from pharmaq.application.errors import (
    AdapterUnavailableError,
    InternalError,
    InvalidRequest,
    InvalidSource,
    RunFailed,
    StageConfigurationError,
    StageExecutionError,
    StageTimeoutError,
    UnsupportedPipeline,
)
from pharmaq.application.ports.run import RunStage, SalesUnitOfWork

__all__ = ["SALES_STAGES", "InvalidRequest", "RunFailed", "RunRequest", "RunService"]

SALES_STAGES = ("discover", "select-report", "import-raw")


def log_failure(stage: str, exc: Exception, code: str) -> None:
    fields = {
        "pipeline": "sales",
        "stage": stage,
        "exception_type": type(exc).__name__,
        "reason_code": code,
    }
    logging.getLogger(__name__).error(
        "pipeline=%(pipeline)s stage=%(stage)s reason=%(reason_code)s exception_type=%(exception_type)s",
        fields,
        extra=fields,
    )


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
            raise UnsupportedPipeline()
        if not request.source.strip() or "\x00" in request.source:
            raise InvalidSource()
        name = "configuration"
        try:
            if self._stages.keys() != set(SALES_STAGES):
                raise StageConfigurationError()
            if request.dry_run:
                return SALES_STAGES
            if self._unit is None or not all(map(callable, self._stages.values())):
                raise AdapterUnavailableError()

            name = "claim"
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
            log_failure(name, exc, error.code)
            raise error from exc
        except (InvalidRequest, RunFailed) as exc:
            log_failure(name, exc, type(exc).code)
            raise
        except Exception as exc:
            log_failure(name, exc, InternalError.code)
            raise
        return SALES_STAGES

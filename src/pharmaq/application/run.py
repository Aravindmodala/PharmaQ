from collections.abc import Mapping
from dataclasses import dataclass

from pharmaq.application.ports.run import RunStage


@dataclass(frozen=True)
class RunRequest:
    pipeline: str
    source: str
    dry_run: bool = False


class InvalidRequest(ValueError):
    pass


class RunFailed(RuntimeError):
    pass


class RunService:
    def __init__(self, stages: Mapping[str, RunStage | None]) -> None:
        self._stages = stages

    def run(self, request: RunRequest) -> tuple[str, ...]:
        if request.pipeline != "sales":
            raise InvalidRequest("Unsupported pipeline. Choose sales.")
        if not request.source.strip() or "\x00" in request.source:
            raise InvalidRequest("Provide a valid file reference.")
        if not self._stages:
            raise RunFailed("No stages configured.")
        if request.dry_run:
            return tuple(self._stages)
        if None in self._stages.values():
            raise RunFailed("Sales execution is unavailable. Use --dry-run.")

        for name, stage in self._stages.items():
            assert stage is not None
            try:
                stage(request.source)
            except Exception as exc:
                raise RunFailed(f"Stage failed: {name}") from exc
        return tuple(self._stages)

from typing import Protocol


class RunStage(Protocol):
    def __call__(self, source: str, /) -> None:
        """Process a source reference or raise an error to stop the run."""

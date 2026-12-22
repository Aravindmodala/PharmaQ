from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class InputIdentity:
    business: str
    source_id: str
    version: str

    def __post_init__(self) -> None:
        if not all(
            part.strip() for part in (self.business, self.source_id, self.version)
        ):
            raise ValueError("Incomplete input identity")


@dataclass
class RunContext[T]:
    source: str
    identity: InputIdentity
    transaction: T
    file_ref: str | None = None
    report_id: str | None = None


type RunStage[T] = Callable[[RunContext[T]], None]


class SalesUnitOfWork[T](Protocol):
    def claim(self, source: str) -> AbstractContextManager[RunContext[T] | None]:
        """Resolve stable scoped content identity and exclusively claim it.

        Yield None only for committed work. Otherwise yield a fresh context
        bound to the claimed input and transaction. Commit all stage effects
        with completion on normal exit. Roll back and propagate on failure.
        """

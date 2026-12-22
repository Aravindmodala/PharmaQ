import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from threading import Barrier

import pytest

from pharmaq.application.errors import (
    AdapterUnavailableError,
    InvalidRequest,
    RunFailed,
    StageConfigurationError,
    StageExecutionError,
    StageTimeoutError,
)
from pharmaq.application.ports.run import InputIdentity, RunContext
from pharmaq.application.run import RunRequest, RunService
from pharmaq.cli import main

REQUEST = RunRequest("sales", "synthetic.xlsx")
PREVIEW = RunRequest("sales", REQUEST.source, True)
ARGS = ["run", "--pipeline", "sales", "--file", REQUEST.source]
ORDER = ("discover", "select-report", "import-raw")


def test_cli_ignores_raw_exception_text_and_preserves_chain(store, capsys, caplog):
    cause = PermissionError("private-path")
    failure = RunFailed()
    failure.args = ("private-token",)

    def fail(ctx):
        raise failure from cause

    service = RunService(dict.fromkeys(ORDER, fail), store)
    assert main(ARGS, service=service) == 1
    assert failure.__cause__ is cause
    assert capsys.readouterr().err.strip() == RunFailed.public_message
    assert "private-" not in caplog.text


@pytest.mark.parametrize(
    "failure, status, code",
    [
        (InvalidRequest, 2, "INVALID_REQUEST"),
        (RunFailed, 1, "RUN_FAILED"),
        (StageExecutionError, 1, "IO_FAILURE"),
        (TimeoutError, 1, "TIMEOUT"),
        (TypeError, 1, "INTERNAL_ERROR"),
    ],
)
def test_private_stage_payload_never_reaches_output(
    store, capsys, caplog, failure, status, code
):
    secret = "postgresql://demo:private-token@db/test\nforged-event"

    def fail(ctx):
        raise failure(secret)

    stages = {**dict.fromkeys(ORDER, write), "select-report": fail}
    assert main(ARGS, service=RunService(stages, store)) == status
    output = capsys.readouterr()
    assert not output.out
    assert "private-token" not in output.err + caplog.text
    assert "forged-event" not in output.err + caplog.text
    (record,) = caplog.records
    assert record.pipeline == "sales"
    assert record.stage == "select-report"
    assert record.exception_type == failure.__name__
    assert record.reason_code == code
    assert record.exc_info is None
    assert "private-token" not in repr(vars(record))


class TestStore:
    """Disposable unit of work for one synthetic content version."""

    @contextmanager
    def claim(self, source):
        identity = InputIdentity("business", "sales-folder", "version-1")
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute(
                "INSERT INTO claims VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
                (identity.business, identity.source_id, identity.version),
            )
            yield RunContext(source, identity, db) if result.rowcount else None

    def count(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT count(*) FROM effects").fetchone()[0]


@pytest.fixture
def store(tmp_path):
    unit = TestStore()
    unit.path = tmp_path / "test.db"
    with closing(sqlite3.connect(unit.path)) as db:
        db.execute(
            "CREATE TABLE claims (business, source, version, UNIQUE(business, source, version))"
        )
        db.execute("CREATE TABLE effects (value)")
    return unit


@pytest.mark.parametrize("keys", [(), ORDER[:1], (*ORDER, "extra")])
@pytest.mark.parametrize("request_data", [REQUEST, PREVIEW])
def test_invalid_plan_precedes_claim(keys, request_data, store):
    calls = []
    with pytest.raises(StageConfigurationError):
        RunService(dict.fromkeys(keys, calls.append), store).run(request_data)
    assert not calls


def test_live_requires_every_adapter_and_transaction(store):
    calls = []
    stages = dict.fromkeys(ORDER, calls.append)
    with pytest.raises(AdapterUnavailableError):
        RunService(stages).run(REQUEST)
    stages["import-raw"] = None
    with pytest.raises(AdapterUnavailableError):
        RunService(stages, store).run(REQUEST)
    assert not calls


def test_fixed_order_snapshot_and_handoff(store):
    calls = []

    def discover(ctx):
        stages.clear()
        ctx.file_ref = "verified"
        calls.append("discover")

    def select(ctx):
        assert ctx.file_ref == "verified"
        ctx.report_id = "sales-v1"
        calls.append("select-report")

    def load(ctx):
        assert ctx.report_id == "sales-v1"
        calls.append("import-raw")

    stages = {"import-raw": load, "select-report": select, "discover": discover}
    service = RunService(stages, store)
    stages["discover"] = None
    assert service.run(PREVIEW) == ORDER
    assert not calls
    assert service.run(REQUEST) == ORDER
    assert tuple(calls) == ORDER
    assert not stages


def write(ctx):
    ctx.transaction.execute("INSERT INTO effects VALUES (?)", (ctx.source,))


def test_failure_rolls_back_then_retry_commits_once(store, capsys, caplog):
    def fail(ctx):
        raise TimeoutError(ctx.source)

    stages = dict.fromkeys(ORDER, write)
    service = RunService({**stages, "import-raw": fail}, store)
    with pytest.raises(StageTimeoutError) as error:
        service.run(REQUEST)
    assert isinstance(error.value.__cause__, TimeoutError)
    assert error.value.stage == "import-raw"
    assert error.value.code == "TIMEOUT"
    assert main(ARGS, service=service) == 1
    assert store.count() == 0
    assert "stage=import-raw reason=TIMEOUT" in caplog.text
    assert REQUEST.source not in caplog.text + capsys.readouterr().err

    retry = RunService(stages, store)
    assert main(ARGS, service=retry) == 0
    assert (
        "Completed sales: discover -> select-report -> import-raw"
        in capsys.readouterr().out
    )
    assert main(ARGS, service=retry) == 0
    assert "already completed" in capsys.readouterr().out
    assert store.count() == 3


def test_io_failure_preserves_private_cause(store):
    def fail(ctx):
        raise PermissionError(ctx.source)

    with pytest.raises(StageExecutionError) as error:
        RunService(dict.fromkeys(ORDER, fail), store).run(REQUEST)
    assert error.value.code == "IO_FAILURE"
    assert isinstance(error.value.__cause__, PermissionError)
    assert REQUEST.source not in str(error.value)


def test_concurrent_claims_share_one_commit(store):
    barrier = Barrier(2)

    def run(source):
        service = RunService(dict.fromkeys(ORDER, write), store)
        barrier.wait(timeout=5)
        return service.run(RunRequest("sales", source))

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(run, [REQUEST.source, "renamed.xlsx"]))
    assert sorted(results) == [(), ORDER]
    assert store.count() == 3


def test_defect_propagates_to_cli_boundary(store, capsys, caplog):
    def bug(ctx):
        raise TypeError(ctx.source)

    service = RunService(dict.fromkeys(ORDER, bug), store)
    with pytest.raises(TypeError):
        service.run(REQUEST)
    assert main(ARGS, service=service) == 1
    assert "INTERNAL_ERROR" in caplog.text
    assert REQUEST.source not in caplog.text + capsys.readouterr().err

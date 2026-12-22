import pytest

from pharmaq import main as entry_point
from pharmaq.application.run import SALES_STAGES, RunService
from pharmaq.cli import main

SALES = ["run", "--pipeline", "sales", "--file", "synthetic.xlsx"]


def test_bootstrap_failure_is_sanitized(monkeypatch, capsys, caplog):
    def fail():
        raise RuntimeError("private-token")

    monkeypatch.setattr("pharmaq.cli.build_run_service", fail)
    assert main(SALES) == 1
    assert "private-token" not in capsys.readouterr().err + caplog.text
    (record,) = caplog.records
    assert record.stage == "bootstrap"
    assert record.exception_type == "RuntimeError"
    assert record.reason_code == "INTERNAL_ERROR"


@pytest.mark.parametrize("args", [["--help"], ["run", "--help"], [*SALES, "--dry-run"]])
def test_help_and_preview_skip_all_stages(args, capsys):
    calls = []
    assert (
        main(args, service=RunService(dict.fromkeys(SALES_STAGES, calls.append))) == 0
    )
    assert not calls
    assert capsys.readouterr().out


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["run"],
        SALES[:-1],
        [*SALES[:-1], "  "],
        ["run", "--pipeline", "unknown", "--file", "synthetic.xlsx"],
        [*SALES, "--dry"],
    ],
)
def test_invalid_input_precedes_execution(args, capsys):
    calls = []
    assert (
        main(args, service=RunService(dict.fromkeys(SALES_STAGES, calls.append))) == 2
    )
    assert not calls
    assert "synthetic.xlsx" not in capsys.readouterr().err


@pytest.mark.parametrize(
    "flag, extra",
    [("--file", ["--file", "other.xlsx"]), ("--pipeline", ["--pipeline=sales"])],
)
def test_repeated_options_fail_before_execution(flag, extra, capsys):
    calls = []
    service = RunService(dict.fromkeys(SALES_STAGES, calls.append))
    assert main([*SALES, *extra], service=service) == 2
    assert not calls
    assert capsys.readouterr().err.strip() == f"Specify {flag} only once."


def test_console_entry_point_is_preview_only(capsys):
    assert entry_point([*SALES, "--dry-run"]) == 0
    assert "discover -> select-report -> import-raw" in capsys.readouterr().out
    assert entry_point(SALES) == 1
    assert "unavailable" in capsys.readouterr().err

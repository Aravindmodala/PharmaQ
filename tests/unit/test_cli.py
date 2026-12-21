import pytest

from pharmaq import main as entry_point
from pharmaq.application.run import RunService
from pharmaq.cli import main

SALES = ["run", "--pipeline", "sales", "--file", "synthetic.xlsx"]


def test_sales_stages_run_in_order():
    calls = []
    service = RunService(
        {
            "discover": lambda source: calls.append(("discover", source)),
            "import": lambda source: calls.append(("import", source)),
        }
    )
    assert main(SALES, service=service) == 0
    assert calls == [("discover", "synthetic.xlsx"), ("import", "synthetic.xlsx")]


@pytest.mark.parametrize("args", [["--help"], ["run", "--help"], [*SALES, "--dry-run"]])
def test_help_and_preview_skip_all_stages(args, capsys):
    calls = []
    assert main(args, service=RunService({"discover": calls.append})) == 0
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
    assert main(args, service=RunService({"discover": calls.append})) == 2
    assert not calls
    assert "synthetic.xlsx" not in capsys.readouterr().err


@pytest.mark.parametrize(
    "flag, extra",
    [("--file", ["--file", "other.xlsx"]), ("--pipeline", ["--pipeline=sales"])],
)
def test_repeated_options_fail_before_execution(flag, extra, capsys):
    calls = []
    service = RunService({"discover": calls.append})
    assert main([*SALES, *extra], service=service) == 2
    assert not calls
    assert capsys.readouterr().err.strip() == f"Specify {flag} only once."


def test_failure_stops_run_and_redacts_details(capsys):
    def fail(source):
        raise OSError(source)

    calls = []
    service = RunService({"discover": fail, "import": calls.append})
    assert main(SALES, service=service) == 1
    assert not calls
    assert capsys.readouterr().err.strip() == "Stage failed: discover"


def test_missing_adapter_prevents_partial_execution():
    calls = []
    service = RunService({"discover": calls.append, "import": None})
    assert main(SALES, service=service) == 1
    assert not calls


def test_console_entry_point_is_preview_only(capsys):
    assert entry_point([*SALES, "--dry-run"]) == 0
    assert "discover -> select-report -> import-raw" in capsys.readouterr().out
    assert entry_point(SALES) == 1
    assert "unavailable" in capsys.readouterr().err

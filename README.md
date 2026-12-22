# PharmaQ

PharmaQ turns distributor reports into traceable, reconciled metrics.

## Local setup

Run from the repository root with Python 3.12+ and uv.

```sh
uv sync --locked
uv run --locked python -c "import pharmaq, pharmaq.domain, pharmaq.application.ports, pharmaq.adapters"
uv run --locked pytest tests/unit -q
```

## Preview a sales run

```sh
uv run --locked pharmaq run --help
uv run --locked pharmaq run --pipeline sales --file synthetic.xlsx --dry-run
```

Specify `--pipeline` and `--file` exactly once per run. Repeating either exits
with code 2 before any stage runs, even when the values match.

The preview lists planned stages without opening the file or connecting to a
service. It does not verify file existence or workbook contents. Live execution
returns an error until the import adapters are connected in #29.

The sales plan always runs `discover`, `select-report`, then `import-raw`.
Missing or extra stage names invalidate the plan. Live adapters must share
one claimed transaction and pass results through a fresh run context.
An already committed input is skipped successfully. See the
[runner contract](AGENTS.md#sales-execution) for adapter requirements.

Exit codes are 0 for help or success, 1 for execution failure and 2 for invalid
arguments. The CLI omits input paths and underlying adapter errors from output.

## Package map

| Path under `src/pharmaq/` | Responsibility |
| --- | --- |
| `domain/` | Pure business types and policies |
| `application/` | Use cases that coordinate domain rules |
| `application/ports/` | Interfaces the use cases require |
| `adapters/` | External implementations of those interfaces |
| `cli.py` | Parse arguments, invoke the use case and report exit status |
| `bootstrap.py` | Assemble the ordered sales stages and inject them into RunService |

Keep imports free of I/O. Follow the [package boundaries](docs/decisions/0001-package-boundaries.md)
when adding CLI and bootstrap code. Use snake_case for modules and functions,
PascalCase for classes and `test_*.py` for tests.

Issue #20 will add Python settings code in `src/pharmaq/config/`. Use
`config/settings.example.toml` for a shareable example and keep
`config/settings.toml` local. Keep credentials and real exports out of Git.

## Tests

Keep `tests/unit/` offline. Add further suites as their implementations arrive.

- `tests/integration/` exercises adapters against disposable resources.
- `tests/contracts/` checks interchangeable adapters against shared expectations.
- `tests/fixtures/` contains synthetic data only.
- `tests/architecture/` checks dependency direction.

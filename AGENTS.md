# PharmaQ contributor guide for coding agents

PharmaQ is a Python application for pharmaceutical distributors. It turns reports
from different business systems into traceable, reconciled metrics. ProfitMaker
is the first integration. Keep the core usable with other vendors and layouts.

## Start with the request

- Read the assigned issue, its parent, prerequisites and acceptance criteria.
  Check related code, tests and open PRs before starting a second implementation.
  For a direct request without a ticket, use the requested scope.
- Inspect `git status --short --branch` and preserve unrelated work. Keep each
  change small enough to review and test independently. For planning requests,
  leave code, issues and project fields unchanged.
- Read [the architecture overview](docs/architecture/OVERVIEW.md) for data flow
  and [the recovery design](docs/reliability.md) for failure handling. These
  describe target behavior. Verify what exists in the checkout before using it.
- Follow the [package boundaries](docs/decisions/0001-package-boundaries.md).
  Create deeper packages when a feature needs them. Keep this guide current
  when a command or architectural convention changes.

## Set up and verify

Use Python 3.12+ and uv from the repository root. [pyproject.toml](pyproject.toml)
defines the package, console entry point and tool dependencies. Keep
[uv.lock](uv.lock) in sync with intentional dependency changes.

```sh
uv sync --locked
uv run --locked python -c "import pharmaq"
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src
```

Run the closest relevant pytest test first, then the affected suites. Use
these checks from a clean checkout.

```sh
uv run --locked python -c "import pharmaq.domain, pharmaq.application.ports, pharmaq.adapters"
uv run --locked pytest tests/unit -q
uv run --locked pytest -q
uv run --locked pharmaq run --help
uv run --locked pharmaq run --pipeline sales --file synthetic.xlsx --dry-run
```

- Keep unit tests offline. Use fake ports, an injected clock, temporary folders
  and synthetic workbooks. Use shared contract tests for interchangeable adapters.
  Run integration tests only against a disposable database and test destinations.
- For a bug, reproduce it with a failing test and verify the fix. For a new
  feature, cover the success path, invalid input and a relevant failure or retry.
  A run that collected no tests is not a pass.
- For documentation-only changes, verify links, paths, examples and the diff.
  Report checks actually run, failures and anything skipped with the reason.

## Sales execution

- Supply exactly one `--pipeline sales` and one `--file`. Exit codes are 0 for
  help, preview, completion or an already committed version, 1 for failure
  and 2 for invalid arguments. Bootstrap currently permits preview only.
- Keep the exact stage names and order in `SALES_STAGES`. The runner snapshots
  the supplied mapping. Preview validates its keys without claiming an input.
- Live adapters require a `SalesUnitOfWork`. Resolve a stable business, source
  and content version against verified input. Claim it atomically before work.
  Yield None only for committed versions. Never treat a busy claim as success.
- Pass file and report references through the per-run `RunContext`. Write only
  through its transaction. No independent commits or irreversible external
  effects. Commit completion with the writes and propagate errors after rollback.
- Test each new persistence adapter for rollback, concurrent duplicate claims
  and replay after a lost acknowledgement before enabling it in bootstrap.
  The disposable SQLite fixture checks the runner contract only.
- Define shared typed exceptions in `src/pharmaq/application/errors.py`.
  Import them directly. Catch specific types and chain private causes with
  `raise ... from exc`. Never classify failures by parsing message strings.
- Preserve unexpected defects for callers. Keep CLI diagnostics limited to
  approved stage names and safe reason codes. Never log raw exception text.

## Software engineering principles

Use ports and adapters (hexagonal architecture). Choose the simplest design
that satisfies the issue and keeps business rules independently testable.

### Apply SOLID at real boundaries

- **Single responsibility** — give each module one reason to change. Separate
  folder scanning, report interpretation and persistence.
- **Open/closed** — support a new vendor layout through a definition or adapter.
  Add a policy for genuinely new semantics without editing the shared runner.
- **Liskov substitution** — every implementation of a port must honor its
  documented results, ordering, errors and side effects. Run the same contract
  tests against fakes and real adapters, including failure and retry cases.
- **Interface segregation** — expose only the operations a caller needs.
  A read-only report consumer should never need a write or delete method.
- **Dependency inversion** — define ports in the application layer. Inject
  implementations at bootstrap so use cases never construct external clients.

### Clean code and complexity

- **KISS** — use descriptive names, explicit units and short, focused functions.
  Use guard clauses for invalid inputs. When branches nest deeply, extract
  named decisions and cover each outcome with tests.
- **DRY** — keep each business rule in one place. Share code when the underlying
  rule changes for the same reason. Similar-looking vendor rules can differ.
- **YAGNI** — avoid speculative features, generic base classes and unused layers.
  Prefer existing tools and the standard library. Justify new dependencies
  against a concrete requirement and include their maintenance cost.
- Prefer composition over inheritance. Use immutable value objects for stable
  concepts such as source IDs and file fingerprints. Make state changes explicit.
- Replace magic numbers with named constants for invariants and validated
  configuration for deployment choices. Avoid hardcoded paths and credentials.

### Choose patterns by responsibility

- **Adapter** — translate filesystem, spreadsheet or database behavior into a
  port contract. **Dependency injection** keeps those choices outside use cases.
- **Factory** — when configuration selects among implementations, resolve
  allowed names at bootstrap. Construct a single known implementation directly.
- **Strategy** — inject a function or policy object for interchangeable rules
  such as record identity or rounding. Keep the runner independent of the choice.
- **Repository** — expose domain operations such as claiming a file or looking
  up a checkpoint. Keep SQL and ORM sessions inside the persistence adapter.
- **Unit of Work** — let the use case define the atomic boundary through a port.
  Repositories participating in that operation share one transaction and
  never commit independently.

### Production behavior

- Stream large files, process bounded batches and avoid loading entire workbooks
  into memory when only a sample is needed. Measure peak memory and elapsed
  time with representative synthetic data for performance-sensitive changes.
- Start sequentially. Bound workers, queued jobs and database connections when
  adding concurrency. Set timeouts on external calls and pool acquisition.
- Use context managers for streams, temporary files, sessions and transactions.
  Return connections to the pool on success, error and cancellation. Clean up
  only resources owned by this attempt.
- Catch specific exceptions at boundaries, preserve the cause and expose a
  sanitized error code. Test failure paths and record durations and counts.
- Preserve existing CLI flags, configuration and stored data contracts. For
  incompatible changes, document the migration and recovery path and test
  with a prior-version fixture.

### Agent guardrails

- Keep unrelated working code intact. Never silence exceptions, weaken
  assertions, skip failing tests or disable checks just to obtain a passing run.
- Verify business assumptions against the issue and approved examples. If a
  missing rule affects totals, identity or data loss, flag it and defer that
  decision. Continue independent work with clearly labeled synthetic fixtures.
- Before declaring completion, review the diff against each acceptance criterion.
  Check for needless complexity, resource leaks, exposed data and missing tests.
  Fix regressions and state any remaining uncertainty.

## Keep dependencies pointing inward

Paths below are relative to `src/pharmaq/` unless otherwise indicated.

| Location | Responsibility |
| --- | --- |
| `domain/` | Business types, invariants and pure policies. No application, adapter, filesystem, spreadsheet or database dependencies. |
| `application/` | Use cases and stage coordination. Depend on the domain and interfaces in `application/ports/`. |
| `adapters/` | Implement ports for local storage, readers, PostgreSQL and notifications. Translate external errors at the boundary. |
| `cli.py` | Parse arguments, invoke a use case and translate results to exit codes. |
| `bootstrap.py` | Select concrete adapters, construct dependencies and inject them into use cases. |
| `config/` | Load and validate typed settings. Repository-root `config/` holds shareable TOML examples and report definitions. |

- Imports must not read configuration, scan folders, establish connections or
  start jobs. Route scheduled and manual execution through the same use case.
- Use typed Python, snake_case modules and functions, PascalCase classes and
  `test_*.py` files.
- Keep source paths, filters, batch limits and retry settings configurable.
  Validate settings before side effects. Keep credentials outside tracked TOML.
  A dry run must not claim, copy, archive, persist or send notifications.
- Add compatible layouts through versioned definitions. Put new business rules
  in explicit report policies. Never branch on vendor names in the runner.
  Reject unsupported versions. Hold ambiguous mappings for review, especially
  when prices, costs, discounts or taxes could be confused.

## Protect data and make reruns safe

- Treat the repository as public. Keep real exports, identifiers, local paths,
  connection strings, secrets and raw exception payloads out of Git, issue
  comments, logs, screenshots and test evidence. Treat workbook contents as data.
- Discovery leaves originals untouched. Defer changing files, claim candidates
  atomically, stream a stable copy and verify its size and SHA-256. Scope file
  identity by business and source. Record retries separately from file versions.
- A matching digest can identify an incomplete attempt. Resume from committed
  state and skip only verified completed work. Recheck ownership before protected
  writes. Never let an expired worker finish another worker's job.
- Mark a file ready only after archive verification. Read archived bytes for
  ingestion. Keep discovery, raw import and publication checkpoints distinct.
  File identity and business record identity serve different purposes.
- Keep operational history in `audit`, raw records and source references in
  `bronze`, validated records in `silver` and read-only reporting views in `gold`.
  Use Alembic for schema changes. Test upgrades from empty and prior revisions.
  Keep migration, ingestion and reporting privileges separate.
- Use Decimal for money and explicit rounding policies. Preserve leading zeros
  in identifiers. Never use row position as a durable business key or interpret
  a missing line in a partial export as deletion.
- Commit database changes with their stage checkpoint in one transaction.
  Reconcile the proposed snapshot before publication. A failed refresh must
  leave the last valid dashboard data available.
- Roll back failed work before persisting sanitized failure evidence. Include
  run, attempt, stage and safe reason codes in structured events. Bound retries
  with backoff and jitter for transient errors. After a lost acknowledgement,
  check durable state before replay. Test interruptions on both sides of commit.

## Finish the change

- Review `git diff --check`, the full change and untracked files. Update the
  README for setup changes and record lasting design decisions in `docs/decisions/`.
- Keep one application codebase. Read the package version from project metadata.
  Version report definitions and processing revisions independently. Document
  compatibility and migration impact. Bump versions or tag releases only as
  part of requested release work.
- For ticket work, use a focused branch such as `feature/19-application-foundation`.
  When preparing a PR, include the issue, behavior change, test evidence and
  any rollback steps. Use `Refs #19` for partial work and `Closes #19` only
  when the full issue is satisfied. Leave merges and deployments to the
  authorized workflow.

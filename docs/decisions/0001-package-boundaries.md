# 0001 — Keep business rules independent of external systems

## Context

The same sales rules must work with offline tests and different report layouts.
Importing a package must work without credentials, workbooks or a database.

## Decision

- Domain code owns business rules and has no dependencies on other PharmaQ layers.
- Application use cases depend on the domain and define the interfaces they
  need in `application/ports/`. They never construct concrete clients.
- Adapters implement those interfaces and isolate filesystem, spreadsheet and
  database dependencies.
- The CLI parses arguments and calls use cases. Bootstrap constructs and injects
  concrete adapters. Both belong outside the domain and application packages.

Imports perform no application I/O. Defer loading settings, opening files,
connecting to services and starting jobs until explicitly invoked.

## Consequences

Unit tests can supply fake ports. Add a port or adapter only when a use case
needs it. These package boundaries require no data migration.

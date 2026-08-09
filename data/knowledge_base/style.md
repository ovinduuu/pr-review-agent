# Style Guidelines

## Unused imports and variables

Remove unused imports and unused local variables before merging. They add noise,
slow down readers trying to understand what a module actually depends on, and
often signal an incomplete refactor.

## Naming

Use descriptive names for functions and variables. Avoid single-letter names
outside of short loop counters or well-known mathematical contexts. Boolean
variables and functions should read as a yes/no question, e.g. `is_valid`,
`has_permission`.

## Function length and single responsibility

Keep functions focused on a single responsibility. A function that mixes
input parsing, business logic, and I/O in one block is harder to test and
harder to review. Prefer extracting the parsing or I/O into its own function
when a function grows past roughly 40-50 lines.

## Type hints

Public functions should have type hints on their parameters and return value.
This makes the function's contract explicit without needing to read the body,
and lets static tooling catch mismatches early.

## Magic numbers and strings

Avoid unexplained literal numbers or strings scattered through logic (magic
numbers). Give them a named constant when the value has meaning beyond its
immediate use, or add a short comment explaining where the number comes from.

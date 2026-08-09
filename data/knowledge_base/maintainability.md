# Maintainability Guidelines

## Bare except clauses

Avoid `except:` or `except Exception:` without re-raising or logging. Catching
everything silently hides real bugs and makes failures much harder to
diagnose later. Catch the specific exception type you expect, and log or
re-raise anything else.

## Duplicated logic

If the same block of logic (more than a few lines) appears in two or more
places, consider extracting it into a shared function. Duplicated logic drifts
out of sync over time as one copy gets fixed and the other doesn't.

## Error messages

Error messages and log statements should include enough context to debug the
issue without attaching a debugger — the relevant identifier, input value, or
state, not just a generic "something went wrong."

## Dead code

Remove commented-out code and unreachable branches rather than leaving them
"just in case." Version control already preserves the history; dead code left
in place just adds confusion about whether it's still relevant.

## Configuration vs. hardcoding

Values that differ between environments (URLs, timeouts, feature flags)
should come from configuration, not be hardcoded inline. Hardcoded
environment-specific values are a common source of bugs when code is promoted
from development to production.

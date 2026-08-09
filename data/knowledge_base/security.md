# Security Guidelines

## Hardcoded secrets

Never hardcode API keys, passwords, tokens, or other credentials directly in
source code, even temporarily "for testing." Secrets belong in environment
variables or a secrets manager, and should never appear in a diff.

## SQL injection

Never build SQL queries by concatenating or f-string-formatting user input
directly into the query string. Use parameterized queries or an ORM's query
builder, which handle escaping correctly.

## Shell injection

Avoid `subprocess` calls with `shell=True` when any part of the command
includes user-controlled or externally-sourced input. Pass arguments as a
list instead, which avoids shell interpretation entirely.

## Unsafe deserialization

Avoid `pickle.loads`, `yaml.load` (without `SafeLoader`), or `eval`/`exec` on
data that comes from an untrusted source (user input, external APIs, uploaded
files). These can execute arbitrary code during deserialization.

## Path traversal

When building a file path from user-supplied input (a filename, an ID), verify
the resolved path stays within the intended directory before opening it.
Unvalidated input like `../../etc/passwd` can otherwise escape the intended
directory.

## Broad exception handling around auth

Avoid bare `except:` or `except Exception:` around authentication or
authorization checks — a masked exception there can silently allow access
that should have been denied.

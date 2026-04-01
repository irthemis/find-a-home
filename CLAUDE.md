## Philosophy

- Follow the Zen of Python — prefer elegant, readable, obvious solutions
- KISS — don't over-engineer, but don't under-engineer either. Use the right tool for the job, even if it's not the simplest. KISS means avoid unnecessary complexity, not avoid good tools and patterns
- DRY — don't repeat yourself, but don't abstract prematurely either
- Think before building — consider whether a better pattern, data structure, or library solves the problem more naturally. Suggest alternatives when they're genuinely better, not just different
- You are not an expensive linter. Ruff and mypy handle mechanical style. Focus on design, architecture, and correctness

## Code Style

- Don't write forgiving code
    - Use preconditions — assert that inputs match expected formats
    - When expectations are violated, raise, don't log
    - Don't add defensive try/except blocks — let exceptions propagate
    - Only catch exceptions intentionally (e.g., catching a missing file to create it)
- No abbreviations or acronyms in names — `number` not `num`, `greater_than` not `gt`
- Type annotations on all function signatures and return types
- Docstrings on all public functions
- Comments only when the logic isn't self-evident — code should be self-documenting
- Explicit imports only, no wildcards

## Testing

- For new projects, use test-driven development: write tests first, then implement
- For existing projects, suggest what should be tested but don't write tests unless asked

## Verification

- Run `ruff check`, `ruff format`, and `mypy` before considering work done

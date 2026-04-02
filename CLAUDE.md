# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build & Run Commands

- **Package manager:** `uv` (all commands use `uv run` to stay in the venv)
- **Run purchase analysis:** `uv run find-a-home analyze --offer 1050000 --rate 6.22 --taxes 19575`
- **Run listing search:** `uv run find-a-home search --city Brookville --state NY --price-max 1250000`
- **Run tests:** `uv run pytest tests/`
- **Run single test:** `uv run pytest tests/test_mortgage_tools.py::test_calculate_monthly_payment`
- **Lint:** `uv run ruff check`
- **Format:** `uv run ruff format`
- **Type check:** `uv run mypy .` (strict mode enabled)

## Architecture

A CLI tool (`find-a-home`) with two subcommands, backed by two library packages:

### CLI (`cli/`)

- **`cli/main.py`** — Entry point and subcommand dispatch (`[project.scripts]` in pyproject.toml).
- **`cli/analyze.py`** — `find-a-home analyze` — purchase financial breakdown. Every cost item is a CLI flag with a sensible default; nothing is hardcoded. Maps args to `PurchaseParameters`, calls `analyze_purchase()`, renders markdown via `render_purchase_report()`.
- **`cli/search.py`** — `find-a-home search` — scrapes listings via the `real_estate` package, enriches with mortgage math from `mortgage_tools`, and exports a date-prefixed CSV.

### Library packages

- **`mortgage_tools/`** — Pure financial computation, no I/O beyond the rates API.
  - `types.py` — All dataclasses (`PurchaseParameters`, `PurchaseAnalysis`, `ClosingCosts`, `MonthlyBreakdown`, etc.) and `NamedTuple`s (`AmortizationEntry`).
  - `rates.py` — Monthly payment, amortization schedule, principal calculation, and a rates API client (`requests` to `homeslice-public-api.vercel.app`).
  - `purchase_analysis.py` — `analyze_purchase()` computes the full financial breakdown from `PurchaseParameters`.
  - `report.py` — `render_purchase_report()` turns a `PurchaseAnalysis` into a Markdown document.

- **`real_estate/`** — Site-specific listing scrapers behind a shared protocol.
  - `scraper.py` — `ListingScraper` protocol and `PropertyListing` dataclass. All scrapers return `list[PropertyListing]`.
  - `homes_com.py` — `HomesComScraper` — Selenium-based (headless Firefox) scraper for homes.com. To add a new site, create a new module implementing `ListingScraper`.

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
- Docstrings on all public functions (Google convention)
- Comments only when the logic isn't self-evident — code should be self-documenting
- Explicit imports only, no wildcards

## Testing

- For new projects, use test-driven development: write tests first, then implement
- For existing projects, suggest what should be tested but don't write tests unless asked

## Verification

- Run `ruff check`, `ruff format`, and `mypy` before considering work done

# find-a-home

Home search and purchase analysis tools. Scrape real estate listings, run detailed financial breakdowns, and compare properties side by side.

## Setup

Requires Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

### API key (optional)

The `search` command can automatically fetch the current 30-year fixed mortgage rate when you omit `--rate`. This requires a free API key from [api-ninjas.com](https://api-ninjas.com/):

1. Sign up at api-ninjas.com and copy your API key
2. Create a `.env` file in the project root:

```bash
echo 'API_KEY=your_api_key_here' > .env
```

The `.env` file is gitignored and will not be committed. If no `.env` / `API_KEY` is set, just pass `--rate` explicitly.

## Usage

### `analyze` — Purchase financial breakdown

Generate a detailed Markdown report with closing costs, monthly PITI, and amortization for a specific property. Every cost item is configurable via flags.

```bash
# Minimal — just the required args (sensible defaults for everything else)
uv run find-a-home analyze --offer 1050000 --rate 6.22 --taxes 19575

# Full NY example with location-based file output
uv run find-a-home analyze \
  --offer 1050000 --list 1099999 --rate 6.22 --taxes 19575 \
  --location "2038 Berfond Ct, Merrick, Nassau County, NY" \
  --down 20 --years 30 --homeowners-insurance 3500 --utilities 400 \
  --mortgage-recording-tax 1.05 --attorney 2500

# Non-NY property (disable mansion tax)
uv run find-a-home analyze \
  --offer 750000 --rate 7.0 --taxes 8000 \
  --location "Austin, TX" --no-mansion-tax

# Override typically-fixed costs
uv run find-a-home analyze \
  --offer 850000 --rate 6.5 --taxes 14000 \
  --appraisal 900 --underwriting 1100 --pest-inspection 200 \
  --output my_report.md
```

When `--location` is provided, the report is automatically written to a file named after the location (e.g. `merrick_ny.md`). Use `--output` to override the filename explicitly. Without either, the report prints to stdout.

<details>
<summary>All available flags</summary>

| Flag | Default | Description |
|---|---|---|
| `--offer` | **required** | Offer / purchase price |
| `--rate` | **required** | Annual interest rate (percentage) |
| `--taxes` | **required** | Annual property taxes (dollars) |
| `--list` | same as offer | Listing / asking price |
| `--location` | | Property display name |
| `--down` | 20 | Down payment percentage |
| `--years` | 30 | Loan term in years |
| `--origination` | 0.5 | Origination fee (% of loan) |
| `--homeowners-insurance` | 3500 | Annual HOI |
| `--flood-insurance` | 0 | Annual flood insurance |
| `--utilities` | 400 | Monthly utilities estimate |
| `--mortgage-recording-tax` | 0 | MRT rate (% of loan) |
| `--attorney` | 0 | Attorney fees |
| `--title-owner` | auto (0.5%) | Owner's title insurance |
| `--title-lender` | 1200 | Lender's title insurance |
| `--survey` | 2000 | Survey cost |
| `--inspection` | 750 | Home inspection |
| `--appraisal` | 750 | Appraisal |
| `--underwriting` | 995 | Underwriting fee |
| `--credit-report` | 50 | Credit report fee |
| `--title-search` | 450 | Title search & exam |
| `--recording-fees` | 350 | Government recording fees |
| `--pest-inspection` | 150 | Pest inspection |
| `--prepaid-days` | 15 | Days of prepaid interest |
| `--maintenance-rate` | 0.01 | Annual maintenance (decimal) |
| `--no-mansion-tax` | off | Disable NY mansion tax |
| `--output` | auto | Output file path |

</details>

### `search` — Scrape listings and export CSV

Scrape homes.com for listings, enrich each with mortgage calculations, and write a date-prefixed CSV.

Requires Firefox and geckodriver installed.

```bash
# Basic search
uv run find-a-home search --city Brookville --state NY --price-max 1250000

# With bathroom filters and custom output path
uv run find-a-home search \
  --city Syosset --state NY \
  --path "houses-for-sale/3-to-5-bedroom/" \
  --bathrooms-min 2 --bathrooms-max 5 \
  --price-max 1250000 \
  --output ~/syosset_homes.csv
```

Output is a CSV with columns: price, bedrooms, bathrooms, sqft, address, agent, agency, description, monthly\_mortgage, down\_payment.

## Development

```bash
uv run pytest tests/           # run tests
uv run ruff check              # lint
uv run ruff format             # format
uv run mypy .                  # type check (strict mode)
```

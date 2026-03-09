# Governance Alpha Extractor

Data pipeline that scrapes DeFi governance forums and uses AI to extract actionable "alpha" -- the important proposals, parameter changes, and strategic shifts that most people miss.

Built for [DeFiLlama](https://defillama.com).

## What it does

1. **Scrapes** Discourse governance forums (Aave, Uniswap, Arbitrum, Lido, Sky/MakerDAO)
2. **Analyzes** topics through Claude to identify high-impact governance activity
3. **Generates** structured reports (markdown + JSON) with impact ratings, status tracking, and source links

## Quick start

```bash
export ANTHROPIC_API_KEY=sk-ant-...
uv run --with requests --with anthropic python main.py --days 7
```

## Usage

```bash
python main.py                          # All protocols, last 7 days
python main.py --days 3                 # Last 3 days
python main.py --protocol Aave         # Single protocol
python main.py --scrape-only           # Just scrape, no AI analysis
```

## Output

- `artifacts/governance-alpha-{date}.md` -- Human-readable report with executive summary
- `artifacts/governance-alpha-{date}.json` -- Machine-readable digest for downstream integrations

## Alpha types tracked

- NEW_PRODUCT -- New protocol launches, features, vaults
- PARAMETER_CHANGE -- Interest rates, collateral factors, fees
- TREASURY -- Large allocations, diversification, buybacks
- TOKEN_ECONOMICS -- Emissions, burns, staking changes
- TECHNICAL_UPGRADE -- Chain upgrades, architecture changes
- RISK_EVENT -- Bad debt, exploits, depegs
- STRATEGIC -- Governance structure changes, key contributor exits
- PARTNERSHIP -- Integrations, deployments on new chains

## Adding a protocol

Edit `config.py` and add a new entry to the `FORUMS` dict with the Discourse base URL and governance-relevant category IDs. Find category IDs at `{forum_url}/categories.json`.

## Requirements

- Python 3.11+
- `requests` + `anthropic` packages (auto-installed by `uv run --with`)
- Anthropic API key

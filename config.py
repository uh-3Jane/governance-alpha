"""Configuration for governance forum scraping."""

import os
from pathlib import Path

# Directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "raw"
ARTIFACTS_DIR = BASE_DIR / "artifacts"

# Claude API
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = "claude-sonnet-4-20250514"

# Scraping
REQUEST_DELAY = 1.0  # seconds between requests per forum
HIGH_SIGNAL_MIN_REPLIES = 5
HIGH_SIGNAL_MIN_VIEWS = 100

# Forum definitions with governance-relevant categories
FORUMS = {
    "Aave": {
        "base_url": "https://governance.aave.com",
        "categories": [
            {"id": 4, "slug": "governance", "name": "Governance"},
            {"id": 7, "slug": "risk", "name": "Risk"},
            {"id": 26, "slug": "development", "name": "Development"},
        ],
    },
    "Uniswap": {
        "base_url": "https://gov.uniswap.org",
        "categories": [
            {"id": 9, "slug": "temperature-check", "name": "Temperature Check"},
            {"id": 5, "slug": "proposal-discussion", "name": "Requests for Comment"},
            {"id": 10, "slug": "consensus-check", "name": "Consensus Check"},
        ],
    },
    "Arbitrum": {
        "base_url": "https://forum.arbitrum.foundation",
        "categories": [
            {"id": 7, "slug": "proposals", "name": "Proposals"},
            {"id": 70, "slug": "early-idea-discussion", "name": "Early Idea Discussion"},
            {"id": 6, "slug": "governance", "name": "Governance"},
            {"id": 52, "slug": "security-council", "name": "Security Council"},
        ],
    },
    "Lido": {
        "base_url": "https://research.lido.fi",
        "categories": [
            {"id": 9, "slug": "proposals", "name": "Proposals"},
        ],
    },
    "Sky (MakerDAO)": {
        "base_url": "https://forum.sky.money",
        "categories": [
            {"id": 92, "slug": "sky-core", "name": "Sky Core"},
            {"id": 84, "slug": "spark-prime", "name": "Spark Prime"},
            {"id": 94, "slug": "proposal-ideas", "name": "Ecosystem Proposals"},
            {"id": 78, "slug": "alignment-conserver", "name": "Alignment Conservers"},
        ],
    },
}

"""
Governance Alpha Extractor -- PoC

Scrapes DeFi governance forums and uses Claude AI to extract
actionable governance alpha.

Usage:
    python main.py                          # All protocols, last 7 days
    python main.py --days 3                 # Last 3 days
    python main.py --protocol Aave          # Single protocol
    python main.py --scrape-only            # Just scrape, no AI analysis
"""

import argparse
import sys

from config import FORUMS, ANTHROPIC_API_KEY
from scraper import scrape_forum, scrape_all
from analyzer import analyze_protocol, analyze_all
from report import generate_report


def main():
    parser = argparse.ArgumentParser(description="Extract alpha from DeFi governance forums")
    parser.add_argument("--days", type=int, default=7, help="Number of days to look back (default: 7)")
    parser.add_argument("--protocol", type=str, help="Single protocol to scrape (e.g., Aave, Uniswap)")
    parser.add_argument("--scrape-only", action="store_true", help="Only scrape, skip AI analysis")
    args = parser.parse_args()

    # Validate protocol name
    if args.protocol:
        # Case-insensitive match
        matched = None
        for name in FORUMS:
            if name.lower() == args.protocol.lower():
                matched = name
                break
        if not matched:
            print(f"Unknown protocol: {args.protocol}")
            print(f"Available: {', '.join(FORUMS.keys())}")
            sys.exit(1)
        protocols = [matched]
    else:
        protocols = list(FORUMS.keys())

    # Check API key
    if not args.scrape_only and not ANTHROPIC_API_KEY:
        print("WARNING: ANTHROPIC_API_KEY not set. AI analysis will be skipped.")
        print("Set it with: export ANTHROPIC_API_KEY=sk-ant-...")
        print("Continuing with scrape-only mode.\n")
        args.scrape_only = True

    # Step 1: Scrape
    print("=" * 60)
    print(f"GOVERNANCE ALPHA EXTRACTOR")
    print(f"Protocols: {', '.join(protocols)}")
    print(f"Period: last {args.days} days")
    print("=" * 60)

    scraped = {}
    for protocol in protocols:
        scraped[protocol] = scrape_forum(protocol, args.days)

    total_topics = sum(len(t) for t in scraped.values())
    print(f"\nTotal topics scraped: {total_topics}")

    if args.scrape_only:
        print("\nScrape-only mode. Skipping AI analysis.")
        print("Raw data saved to data/raw/")
        return

    # Step 2: Analyze
    print("\n" + "=" * 60)
    print("AI ANALYSIS")
    print("=" * 60)

    alpha_data = {}
    for protocol in protocols:
        base_url = FORUMS[protocol]["base_url"]
        alpha_data[protocol] = analyze_protocol(protocol, scraped[protocol], base_url)

    total_alpha = sum(len(a) for a in alpha_data.values())
    print(f"\nTotal alpha items extracted: {total_alpha}")

    # Step 3: Generate report
    print("\n" + "=" * 60)
    print("GENERATING REPORT")
    print("=" * 60)

    md_path, json_path = generate_report(alpha_data, args.days)
    print(f"\nMarkdown report: {md_path}")
    print(f"JSON digest: {json_path}")
    print("\nDone.")


if __name__ == "__main__":
    main()

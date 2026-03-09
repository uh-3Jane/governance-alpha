"""AI-powered governance alpha extraction using Claude."""

import json
import re

import anthropic

from config import ANTHROPIC_API_KEY, MODEL

SYSTEM_PROMPT = """You are a DeFi governance analyst who extracts actionable "alpha" from governance forum discussions. Alpha is information that would be valuable to DeFi users, traders, investors, and protocol participants -- things that move markets, change risk profiles, or signal strategic shifts.

You will receive a batch of governance forum topics (with post content for the most active ones). Your job is to identify the significant items and ignore the noise.

IGNORE: routine operational updates, welcome/introduction posts, delegate platforms, minor parameter tweaks with no material impact, posts with no substantive discussion.

FOCUS ON: new product launches, significant parameter changes (interest rates, collateral factors, fee structures), treasury actions (large allocations, diversification), partnerships/integrations, risk events (bad debt, exploits, depegs), token economics changes (emissions, buybacks, staking), major technical upgrades, controversial proposals with split community sentiment."""

USER_PROMPT_TEMPLATE = """Here are recent governance forum topics from **{protocol}**'s governance forum ({base_url}):

{topics_text}

---

Extract the actionable governance alpha from these topics. For each significant item, return a JSON array where each element has:

- "headline": One-line summary, like a news headline (max 100 chars)
- "alpha_type": One of: NEW_PRODUCT, PARAMETER_CHANGE, TREASURY, PARTNERSHIP, RISK_EVENT, TOKEN_ECONOMICS, TECHNICAL_UPGRADE, STRATEGIC, OTHER
- "impact": "HIGH", "MEDIUM", or "LOW"
- "summary": 2-3 sentence explanation of what is happening and why it matters to DeFi participants
- "status": One of: DISCUSSION, TEMP_CHECK, FORMAL_VOTE, PASSED, REJECTED, IMPLEMENTED
- "source_url": The forum topic URL
- "topic_title": The original topic title
- "date": The date of the topic or most recent relevant activity (YYYY-MM-DD format), taken from the Created date shown in the topic metadata

Return ONLY the JSON array, no other text. If there are no significant items, return an empty array [].
Prioritize quality over quantity -- only include items that would genuinely make someone say "oh, I didn't know that" or that could affect trading/investment decisions."""


def _format_topics(topics: list[dict], base_url: str) -> str:
    """Format topics into text for the LLM prompt."""
    parts = []
    for t in topics:
        section = f"### {t['title']}\n"
        section += f"URL: {t['url']}\n"
        section += f"Created: {t['created_at'][:10]} | Replies: {t['reply_count']} | Views: {t['views']} | Likes: {t['like_count']}\n"

        if "posts" in t and t["posts"]:
            for i, p in enumerate(t["posts"]):
                label = "OP" if i == 0 else f"Reply by {p['username']}"
                # Strip HTML tags for cleaner input, keep text
                content = re.sub(r"<[^>]+>", " ", p["content"])
                content = re.sub(r"\s+", " ", content).strip()
                # Truncate very long posts
                if len(content) > 2000:
                    content = content[:2000] + "... [truncated]"
                section += f"\n**{label}** ({p['like_count']} likes):\n{content}\n"
        parts.append(section)

    return "\n---\n".join(parts)


def analyze_protocol(protocol: str, topics: list[dict], base_url: str) -> list[dict]:
    """
    Send topics to Claude for alpha extraction.
    Returns a list of alpha item dicts.
    """
    if not topics:
        print(f"  [{protocol}] No topics to analyze")
        return []

    if not ANTHROPIC_API_KEY:
        print(f"  [{protocol}] ANTHROPIC_API_KEY not set, skipping AI analysis")
        return []

    topics_text = _format_topics(topics, base_url)

    # If content is very large, chunk it
    # Claude sonnet context is ~200k tokens, but let's be reasonable
    if len(topics_text) > 80000:
        topics_text = topics_text[:80000] + "\n\n... [remaining topics truncated for context limit]"

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    print(f"  [{protocol}] Sending {len(topics)} topics to Claude for analysis...")

    message = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": USER_PROMPT_TEMPLATE.format(
                    protocol=protocol,
                    base_url=base_url,
                    topics_text=topics_text,
                ),
            }
        ],
    )

    response_text = message.content[0].text.strip()

    # Parse JSON from response
    try:
        # Handle case where response has markdown code fences
        if response_text.startswith("```"):
            response_text = re.sub(r"^```(?:json)?\n?", "", response_text)
            response_text = re.sub(r"\n?```$", "", response_text)
        alpha_items = json.loads(response_text)
        print(f"  [{protocol}] Extracted {len(alpha_items)} alpha items")
        return alpha_items
    except json.JSONDecodeError as e:
        print(f"  [{protocol}] Failed to parse Claude response as JSON: {e}")
        print(f"  Response preview: {response_text[:200]}")
        return []


def analyze_all(scraped_data: dict[str, list[dict]]) -> dict[str, list[dict]]:
    """Analyze all scraped protocols."""
    from config import FORUMS

    results = {}
    for protocol, topics in scraped_data.items():
        base_url = FORUMS[protocol]["base_url"]
        results[protocol] = analyze_protocol(protocol, topics, base_url)
    return results

import asyncio
import os
from typing import Any

from apify_client import ApifyClient


def _sync_run_actor(token: str, run_input: dict) -> list[dict]:
    """Synchronous Apify actor run — called via run_in_executor to avoid blocking."""
    client = ApifyClient(token=token)
    run = client.actor("apify/google-search-scraper").call(run_input=run_input)
    items = client.dataset(run["defaultDatasetId"]).list_items().items
    # Each item contains an `organicResults` array — flatten them out
    organic = []
    for item in items:
        for r in item.get("organicResults", []):
            organic.append(r)
    return organic


async def _run_actor(token: str, run_input: dict) -> list[dict]:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _sync_run_actor, token, run_input)


async def fetch_ai_news(token: str) -> list[dict]:
    """
    Run two complementary queries and merge results.
    Two passes help cover both product news and strategic news.
    """
    inputs = [
        {
            "queries": (
                "enterprise AI software release announcement 2025 2026 "
                "site:techcrunch.com OR site:venturebeat.com OR "
                "site:zdnet.com OR site:forbes.com OR site:reuters.com"
            ),
            "maxPagesPerQuery": 1,
            "resultsPerPage": 12,
            "mobileResults": False,
            "languageCode": "en",
            "countryCode": "us",
        },
        {
            "queries": (
                "AI agents LLM enterprise productivity tools news week 2026 "
                "ServiceNow Salesforce Microsoft SAP Workday"
            ),
            "maxPagesPerQuery": 1,
            "resultsPerPage": 10,
            "mobileResults": False,
            "languageCode": "en",
            "countryCode": "us",
        },
    ]

    results_a, results_b = await asyncio.gather(
        _run_actor(token, inputs[0]),
        _run_actor(token, inputs[1]),
    )

    # Deduplicate by URL
    seen: set[str] = set()
    merged: list[dict] = []
    for item in results_a + results_b:
        url = item.get("url", "")
        if url and url not in seen:
            seen.add(url)
            merged.append(item)

    return merged[:25]


async def fetch_linkedin_coverage(token: str) -> list[dict]:
    """
    Search Google for recent LinkedIn posts about AI + enterprise to understand
    what angles are already saturated, so Claude can pick gaps.
    LinkedIn blocks direct scraping; Google site: search gives good snippet coverage.
    """
    run_input = {
        "queries": (
            "AI enterprise product management strategy site:linkedin.com "
            "OR AI LLM impact enterprise software site:linkedin.com"
        ),
        "maxPagesPerQuery": 1,
        "resultsPerPage": 10,
        "mobileResults": False,
        "languageCode": "en",
        "countryCode": "us",
    }
    try:
        items = await _run_actor(token, run_input)
        return items[:12]
    except Exception:
        # LinkedIn site: queries sometimes return 0 results — that is fine,
        # Claude will still generate posts without coverage context.
        return []

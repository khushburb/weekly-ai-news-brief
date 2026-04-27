"""
Claude service — uses the `claude` CLI subprocess so no API key is required.
Works with enterprise SSO auth that is already set up in Claude Code.
"""

import asyncio
import json
import re
import shutil
from datetime import date


CLAUDE_BIN = shutil.which("claude") or "claude"
MODEL = "sonnet"   # alias → claude-sonnet-4-6


# ─── Prompts ──────────────────────────────────────────────────────────────────

_NEWS_SYSTEM = (
    "You are a senior AI/tech journalist who covers enterprise software. "
    "Your job is to extract and summarize the most impactful AI news for enterprise "
    "technology leaders, product managers, and CTOs. Focus on things that affect "
    "how companies buy, build, and adopt AI at scale."
)

_NEWS_USER = """Today is {today}. Below are raw Google Search results about AI news.

{raw_results}

Select the TOP 10 most impactful stories for enterprise software professionals this week.
Prioritize: LLM platform releases, enterprise AI tool launches, AI policy/regulation,
major funding events, AI-native SaaS updates, and vendor strategy shifts.

Return ONLY a valid JSON array — no markdown fences, no commentary. Each object:
{{
  "title": "Clear, engaging headline (can be slightly reworded for clarity)",
  "url": "original article URL from the results",
  "summary": "2-3 sentences: what happened and why it matters for enterprise software",
  "impact": "One-line enterprise implication",
  "category": "One of: LLM/Models | Enterprise AI | AI Policy | Funding & M&A | Dev Tools | AI Strategy | Platform Updates",
  "source": "domain name only, e.g. TechCrunch",
  "published_date": "date string if Google showed it, else Recent"
}}"""

_POSTS_SYSTEM = (
    "You are a Principal Product Manager at ServiceNow with 12 years of enterprise "
    "software experience. You've shipped AI features to Fortune 500 customers, "
    "navigated complex procurement cycles, managed stakeholder alignment across Legal, "
    "IT, and Finance, and watched multiple technology hype cycles come and go. "
    "Your LinkedIn posts are known for being specific, opinionated, and grounded in "
    "practitioner reality — not vendor marketing. You write like a thoughtful human, "
    "not a press release."
)

_POSTS_USER = """## AI News This Week
{news_articles}

## What's Already Trending on LinkedIn (avoid these angles):
{linkedin_snippets}

---

Write 3 LinkedIn posts that take angles NOT well-covered above.

Look for: second-order effects nobody is discussing (procurement friction, change mgmt
debt, shadow IT risk, compliance landmines, ROI measurement gaps), contrarian but
informed takes, practitioner insights that only come from shipping real AI products
to real enterprises, nuances about how this affects specific enterprise personas
(CISO, CFO, IT Ops).

Each post must:
1. Open with a bold claim or surprising observation — NOT a question, NOT "Excited to share"
2. Be 200-260 words — punchy but substantive
3. Include at least one specific, credible detail (a number, a named product, a real scenario)
4. End with a closing line that invites reflection — not a generic "What do you think?"
5. Use natural line breaks for readability
6. Include 2-4 targeted hashtags at the end (no #AI #Tech spam)
7. Sound like a human who has lived this — no AI-sounding constructions
8. Be about 3 DIFFERENT news items from the list above

Return ONLY valid JSON — no markdown fences:
{{
  "posts": [
    {{
      "id": 1,
      "tab_label": "5-word tab title",
      "news_reference": "which news item (title or domain)",
      "angle": "One sentence: the specific gap or nuance this post fills",
      "content": "Full LinkedIn post text"
    }}
  ]
}}"""


# ─── Core CLI caller ──────────────────────────────────────────────────────────

async def _call_claude(system: str, user: str) -> str:
    """
    Run `claude -p --output-format json --system-prompt <system> <user>`
    and return the text result.
    """
    cmd = [
        CLAUDE_BIN,
        "-p",
        "--model", MODEL,
        "--output-format", "json",
        "--no-session-persistence",
        "--system-prompt", system,
        user,
    ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        err = stderr.decode().strip()
        raise RuntimeError(f"claude CLI exited with code {proc.returncode}: {err}")

    raw = stdout.decode().strip()

    # --output-format json wraps the response:
    # {"type":"result","subtype":"success","result":"<text>", ...}
    try:
        wrapper = json.loads(raw)
        if isinstance(wrapper, dict) and "result" in wrapper:
            return wrapper["result"]
        # Fallback: maybe it returned the text directly
        return raw
    except json.JSONDecodeError:
        return raw


# ─── JSON extraction helper ───────────────────────────────────────────────────

def _extract_json(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\s*```\s*$", "", text, flags=re.MULTILINE)
    return text.strip()


# ─── Public API ───────────────────────────────────────────────────────────────

async def summarize_news(raw_results: list[dict]) -> list[dict]:
    slim = [
        {
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "description": r.get("description", ""),
            "date": r.get("date", ""),
            "source": r.get("displayedUrl", ""),
        }
        for r in raw_results
    ]

    user_msg = _NEWS_USER.format(
        today=date.today().isoformat(),
        raw_results=json.dumps(slim, indent=2),
    )

    text = await _call_claude(_NEWS_SYSTEM, user_msg)
    return json.loads(_extract_json(text))


async def generate_posts(
    news_articles: list[dict],
    linkedin_items: list[dict],
) -> list[dict]:
    linkedin_snippets = "\n".join(
        f"- {i.get('title', '')}: {i.get('description', '')}"
        for i in linkedin_items[:10]
    ) or "No LinkedIn coverage data available — pick any underexplored angles."

    user_msg = _POSTS_USER.format(
        news_articles=json.dumps(news_articles, indent=2),
        linkedin_snippets=linkedin_snippets,
    )

    text = await _call_claude(_POSTS_SYSTEM, user_msg)
    result = json.loads(_extract_json(text))
    return result["posts"]

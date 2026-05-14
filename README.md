# Weekly AI News Brief

A personal AI-powered tool built for a **Principal PM at ServiceNow** to stay ahead of enterprise AI trends and maintain a strong LinkedIn presence — without spending hours on research.

---

## What It Does

Every week, this app automatically:

1. **Scrapes the internet** for the latest AI news and releases that impact enterprise software (using Apify)
2. **Summarizes the top 10 stories** with links so you can dive deeper into any article
3. **Researches LinkedIn** to find what angles are already being discussed (and avoids them)
4. **Writes 3 LinkedIn posts** with unique, nuanced takes — written as a seasoned Principal PM at ServiceNow, not generic hot takes

The posts focus on **edge cases and enterprise nuances** — second-order effects, procurement friction, compliance landmines, ROI measurement gaps — the kind of insights that only come from someone who has actually shipped AI products to Fortune 500 companies.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python + FastAPI |
| Web Scraping | Apify (free tier) — `google-search-scraper` actor |
| AI / LLM | Claude Sonnet 4.6 via Claude Code CLI (enterprise SSO auth) |
| Frontend | Vanilla JS + CSS (no framework) |
| Deployment | Railway |

---

## Features

- **Dark UI** with two horizontal sections:
  - **Top half** — scrollable grid of 10 news cards with category badges, summaries, enterprise impact notes, and "Read more" links
  - **Bottom half** — 3 tabs, one LinkedIn post per tab, with copy-to-clipboard button and word count
- **Refresh buttons** for news, posts, or both
- **Background cache pre-warming** — data is fetched automatically on startup and every 30 minutes, so page loads are instant (~200ms) for all users
- **No API key needed** — uses Claude Code's enterprise SSO authentication

---

## Requirements

- Python 3.9+
- [Apify](https://apify.com) account (free tier)
- [Claude Code](https://claude.ai/code) CLI installed and authenticated via enterprise SSO
- Railway account (for deployment)

---

## Local Setup

```bash
# 1. Clone the repo
git clone https://github.com/khushburb/weekly-ai-news-brief.git
cd weekly-ai-news-brief

# 2. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your Apify token
cp .env.example .env
# Edit .env and add your APIFY_API_TOKEN

# 5. Run the app
python3 main.py
```

Open **http://localhost:8000** in your browser.

> **Local access URL: http://localhost:8000**
> This only works on your own machine while `python3 main.py` is running.

On first startup, the background job will fetch news and generate posts (~50 seconds). After that, all page loads are instant.

---

## Environment Variables

| Variable | Description |
|----------|-------------|
| `APIFY_API_TOKEN` | Your Apify API token — get it from [apify.com](https://apify.com) → Settings → API tokens |

No Anthropic API key needed — the app uses the `claude` CLI which is authenticated via enterprise SSO.

---

## Project Structure

```
weekly-ai-news-brief/
├── main.py                  # FastAPI server, cache, background refresh loop
├── services/
│   ├── apify_service.py     # Apify scraping — news + LinkedIn coverage research
│   └── claude_service.py    # Claude CLI integration — summarization + post generation
├── static/
│   ├── index.html           # App shell
│   ├── styles.css           # Dark theme UI
│   └── app.js               # Fetch, render, tabs, copy-to-clipboard
├── Procfile                 # Railway deployment config
├── requirements.txt
└── .env.example
```

---

## How the AI Works

### News Summarization
Apify runs two Google Search queries in parallel targeting enterprise AI news sources (TechCrunch, VentureBeat, Forbes, Reuters, ZDNet). Claude picks the top 10 most impactful stories and adds a one-line enterprise implication to each.

### LinkedIn Post Generation
Apify searches LinkedIn via Google `site:linkedin.com` to find what angles are already being covered. Claude then deliberately avoids those angles and writes 3 posts from underrepresented perspectives — things like:
- Procurement and compliance implications nobody is talking about
- Contrarian takes on overhyped announcements
- Practitioner-level insights on how specific enterprise personas (CISO, CFO, IT Ops) are actually affected

Posts are written in the voice of a Principal PM at ServiceNow — specific, opinionated, grounded in real enterprise shipping experience.

---

## Performance

| Scenario | Load Time |
|----------|-----------|
| Page load (cache warm) | ~200ms |
| Manual refresh (force fetch) | 40–60 seconds |
| Cache refresh interval | Every 30 minutes (automatic) |

The 40–60 second pipeline (Apify scrape + Claude inference) only runs in the background — users never wait for it.

---

## Deployment on Railway

```bash
# Install Railway CLI
curl -fsSL https://railway.com/install.sh | sh

# Login
railway login

# Deploy
railway init
railway up

# Set environment variable
railway variables --set "APIFY_API_TOKEN=your_token_here"

# Generate public URL
# Railway dashboard → Settings → Networking → Generate Domain
```

---

## Apify Free Tier Usage

Each refresh runs 3 Apify actor calls (2 for news, 1 for LinkedIn). At free tier rates (~$5/month compute credit) and with the 30-minute cache TTL, the app runs comfortably within free tier limits for personal use.

---

## Built With Claude Code

This entire application — backend, frontend, prompts, and deployment config — was built using [Claude Code](https://claude.ai/code) in a single conversation.

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from services.apify_service import fetch_ai_news, fetch_linkedin_coverage
from services.claude_service import summarize_news, generate_posts

load_dotenv()

logger = logging.getLogger("ainews")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# ─── In-memory cache ──────────────────────────────────────────────────────────

_CACHE: dict = {}
_NEWS_TTL  = 1800   # 30 minutes
_POSTS_TTL = 1800   # 30 minutes
_REFRESH_INTERVAL = 1800   # background refresh every 30 min

_bg_task = None


def _now_ts() -> float:
    return datetime.now(timezone.utc).timestamp()


def _cache_get(key: str, ttl: int):
    entry = _CACHE.get(key)
    if entry and (_now_ts() - entry["ts"]) < ttl:
        return entry["data"]
    return None


def _cache_set(key: str, data):
    _CACHE[key] = {"ts": _now_ts(), "data": data}


# ─── Core data-fetch logic ────────────────────────────────────────────────────

def _apify_token() -> str:
    token = os.getenv("APIFY_API_TOKEN", "")
    if not token:
        raise HTTPException(status_code=500, detail="APIFY_API_TOKEN not configured")
    return token


async def _fetch_and_cache_all():
    """
    Full pipeline: Apify → Claude → cache.
    Runs both Apify calls in parallel, then both Claude calls sequentially
    (posts depend on news output).
    """
    token = _apify_token()

    logger.info("Background refresh: fetching from Apify...")
    raw_news, linkedin_items = await asyncio.gather(
        fetch_ai_news(token),
        fetch_linkedin_coverage(token),
        return_exceptions=True,
    )

    if isinstance(raw_news, Exception) or not raw_news:
        logger.error("Apify news fetch failed: %s", raw_news)
        return
    if isinstance(linkedin_items, Exception):
        logger.warning("LinkedIn fetch failed (non-fatal): %s", linkedin_items)
        linkedin_items = []

    logger.info("Got %d raw articles. Summarizing with Claude...", len(raw_news))
    articles = await summarize_news(raw_news)
    _cache_set("news", {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "articles": articles,
    })
    logger.info("News cache warm (%d articles).", len(articles))

    logger.info("Generating LinkedIn posts with Claude...")
    posts = await generate_posts(articles, linkedin_items)
    _cache_set("posts", {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "linkedin_posts": posts,
    })
    logger.info("Posts cache warm (%d posts).", len(posts))


async def _background_refresh_loop():
    """
    1. Pre-warm cache immediately on startup.
    2. Re-run every 30 minutes so the cache is never stale.
    """
    while True:
        try:
            await _fetch_and_cache_all()
        except Exception as e:
            logger.error("Background refresh error: %s", e)
        await asyncio.sleep(_REFRESH_INTERVAL)


# ─── Lifespan: start/stop background task ─────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate env
    missing = [k for k in ("APIFY_API_TOKEN",) if not os.getenv(k)]
    if missing:
        raise RuntimeError(f"Missing required env vars: {', '.join(missing)}")

    # Start background refresh loop (non-blocking — server starts immediately)
    global _bg_task
    _bg_task = asyncio.create_task(_background_refresh_loop())
    logger.info("Background refresh task started.")
    yield
    # Shutdown
    if _bg_task:
        _bg_task.cancel()


app = FastAPI(title="Weekly AI News Brief", lifespan=lifespan)


# ─── Response helpers ─────────────────────────────────────────────────────────

async def _get_news_data(force: bool = False) -> dict:
    if not force:
        cached = _cache_get("news", _NEWS_TTL)
        if cached:
            return {**cached, "cached": True}

    # Manual force-refresh: run inline (user explicitly asked)
    await _fetch_and_cache_all()
    cached = _cache_get("news", _NEWS_TTL)
    if not cached:
        raise HTTPException(status_code=502, detail="Failed to fetch news")
    return {**cached, "cached": False}


async def _get_posts_data(force: bool = False) -> dict:
    if not force:
        cached = _cache_get("posts", _POSTS_TTL)
        if cached:
            return {**cached, "cached": True}

    await _fetch_and_cache_all()
    cached = _cache_get("posts", _POSTS_TTL)
    if not cached:
        raise HTTPException(status_code=502, detail="Failed to generate posts")
    return {**cached, "cached": False}


# ─── API routes ───────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    cache_status = {
        k: datetime.fromtimestamp(_CACHE[k]["ts"], tz=timezone.utc).isoformat()
        for k in _CACHE
    }
    return {"status": "ok", "cache": cache_status}


@app.get("/api/news")
async def get_news(force: bool = Query(default=False)):
    try:
        return JSONResponse(await _get_news_data(force=force))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/posts")
async def get_posts(force: bool = Query(default=False)):
    try:
        return JSONResponse(await _get_posts_data(force=force))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/all")
async def get_all(force: bool = Query(default=False)):
    try:
        news, posts = await asyncio.gather(
            _get_news_data(force=force),
            _get_posts_data(force=force),
            return_exceptions=True,
        )
        if isinstance(news, Exception):
            news = {"error": str(news), "articles": []}
        if isinstance(posts, Exception):
            posts = {"error": str(posts), "linkedin_posts": []}
        return JSONResponse({"news": news, "posts": posts})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Static files — MUST come after all API routes ───────────────────────────

app.mount("/", StaticFiles(directory="static", html=True), name="static")


# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)

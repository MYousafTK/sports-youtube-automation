"""
MODULE 1: NEWS SCRAPER
━━━━━━━━━━━━━━━━━━━━━
Fetches top football news from:
- RSS Feeds (100% free, no API key)
- NewsAPI (free: 100 req/day)
- The Guardian API (free, generous limits)
"""

import feedparser
import requests
import json
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import RSS_FEEDS, NEWS_API_KEY, GUARDIAN_API_KEY, TOP_STORIES_COUNT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FootballNewsScraper:

    def __init__(self):
        self.stories = []

    # ─────────────────────────────────────────
    # SOURCE 1: RSS Feeds (Completely Free)
    # ─────────────────────────────────────────
    def fetch_rss_feeds(self):
        """Fetch news from all RSS feeds - NO API KEY NEEDED"""
        logger.info("📡 Fetching RSS feeds...")
        stories = []

        for feed_url in RSS_FEEDS:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:5]:  # Top 5 from each feed
                    # Clean the summary text
                    summary = entry.get("summary", "")
                    if summary:
                        soup = BeautifulSoup(summary, "html.parser")
                        summary = soup.get_text()

                    stories.append({
                        "title": entry.get("title", ""),
                        "summary": summary[:500],
                        "url": entry.get("link", ""),
                        "published": entry.get("published", ""),
                        "source": feed.feed.get("title", feed_url),
                    })
                logger.info(f"  ✅ {feed.feed.get('title', feed_url)}: {len(feed.entries)} stories")
            except Exception as e:
                logger.warning(f"  ⚠️  Feed failed {feed_url}: {e}")

        return stories

    # ─────────────────────────────────────────
    # SOURCE 2: NewsAPI (Free: 100 req/day)
    # Get key at: https://newsapi.org/register
    # ─────────────────────────────────────────
    def fetch_newsapi(self, query="football OR soccer OR FIFA OR World Cup"):
        """Fetch from NewsAPI - 100 free requests per day"""
        if not NEWS_API_KEY or NEWS_API_KEY == "your_newsapi_key_here":
            logger.info("  ⏭️  NewsAPI key not set, skipping")
            return []

        logger.info("📰 Fetching from NewsAPI...")
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 10,
            "from": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
            "apiKey": NEWS_API_KEY,
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            stories = []
            for article in data.get("articles", []):
                stories.append({
                    "title": article.get("title", ""),
                    "summary": article.get("description", "") or article.get("content", "")[:500],
                    "url": article.get("url", ""),
                    "published": article.get("publishedAt", ""),
                    "source": article.get("source", {}).get("name", "NewsAPI"),
                })
            logger.info(f"  ✅ NewsAPI: {len(stories)} stories")
            return stories
        except Exception as e:
            logger.warning(f"  ⚠️  NewsAPI failed: {e}")
            return []

    # ─────────────────────────────────────────
    # SOURCE 3: The Guardian API (Free)
    # Get key at: https://bonobo.capi.gutools.co.uk/register/developer
    # ─────────────────────────────────────────
    def fetch_guardian(self, query="football"):
        """Fetch from The Guardian - free API with good football coverage"""
        if not GUARDIAN_API_KEY or GUARDIAN_API_KEY == "your_guardian_api_key_here":
            logger.info("  ⏭️  Guardian API key not set, skipping")
            return []

        logger.info("📰 Fetching from The Guardian...")
        url = "https://content.guardianapis.com/search"
        params = {
            "q": query,
            "section": "football",
            "show-fields": "trailText,headline",
            "order-by": "newest",
            "page-size": 10,
            "api-key": GUARDIAN_API_KEY,
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            stories = []
            for item in data.get("response", {}).get("results", []):
                fields = item.get("fields", {})
                stories.append({
                    "title": fields.get("headline", item.get("webTitle", "")),
                    "summary": fields.get("trailText", "")[:500],
                    "url": item.get("webUrl", ""),
                    "published": item.get("webPublicationDate", ""),
                    "source": "The Guardian",
                })
            logger.info(f"  ✅ Guardian: {len(stories)} stories")
            return stories
        except Exception as e:
            logger.warning(f"  ⚠️  Guardian failed: {e}")
            return []

    # ─────────────────────────────────────────
    # MAIN: Get Top Stories
    # ─────────────────────────────────────────
    def get_top_stories(self, count=TOP_STORIES_COUNT):
        """Combine all sources and return top N unique stories"""
        logger.info("\n🔍 STEP 1: Scraping Football News...")

        all_stories = []
        all_stories.extend(self.fetch_rss_feeds())
        all_stories.extend(self.fetch_newsapi())
        all_stories.extend(self.fetch_guardian())

        # Remove duplicates by title similarity
        seen_titles = set()
        unique_stories = []
        for story in all_stories:
            title_key = story["title"][:50].lower().strip()
            if title_key and title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_stories.append(story)

        # Filter football-relevant stories
        football_keywords = [
            "football", "soccer", "FIFA", "goal", "match", "player",
            "transfer", "league", "cup", "world cup", "stadium", "coach",
            "manager", "premier league", "champions league", "mbappe",
            "ronaldo", "messi", "haaland", "score", "win", "defeat"
        ]
        relevant = []
        for story in unique_stories:
            text = (story["title"] + " " + story["summary"]).lower()
            if any(kw in text for kw in football_keywords):
                relevant.append(story)

        top = relevant[:count] if relevant else unique_stories[:count]

        logger.info(f"\n  📋 Found {len(all_stories)} total → {len(unique_stories)} unique → using top {len(top)}")
        for i, s in enumerate(top, 1):
            logger.info(f"  {i}. {s['title'][:70]}...")

        return top


if __name__ == "__main__":
    scraper = FootballNewsScraper()
    stories = scraper.get_top_stories()
    print(json.dumps(stories, indent=2))

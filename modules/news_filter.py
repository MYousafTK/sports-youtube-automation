"""
MODULE: NEWS FILTER (Step 1b)
Scores and ranks stories by priority before script generation.
Priority: transfers/injuries/tournaments > match recaps > general
"""

import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

HIGH_KW = {
    "transfer": 30, "signs": 28, "signing": 28, "deal": 22, "contract": 18,
    "injury": 28, "injured": 28, "ruled out": 25, "returns": 14,
    "world cup": 30, "final": 25, "semi": 20, "quarter": 18, "knockout": 18,
    "sacked": 28, "fired": 24, "appointed": 24, "resign": 22,
    "record": 18, "historic": 18, "hat-trick": 22, "brace": 14,
    "breaking": 20, "exclusive": 18, "official": 16, "confirmed": 16,
    "penalty": 14, "red card": 16, "ban": 14, "suspended": 16,
}
POPULAR_PLAYERS = {
    "mbappe": 20, "haaland": 20, "messi": 20, "ronaldo": 18,
    "bellingham": 16, "vinicius": 16, "neymar": 14, "salah": 14,
    "kane": 14, "de bruyne": 14, "rashford": 12, "saka": 12,
    "osimhen": 12, "pedri": 12, "yamal": 15, "rodriguez": 10,
    "modric": 12, "benzema": 12, "lewandowski": 12, "son": 10,
}
POPULAR_TEAMS = {
    "manchester city": 15, "real madrid": 15, "barcelona": 15,
    "liverpool": 14, "arsenal": 14, "chelsea": 12, "manchester united": 12,
    "psg": 14, "bayern": 14, "juventus": 12, "inter": 12,
    "brazil": 16, "france": 16, "england": 14, "argentina": 16,
    "spain": 14, "germany": 13, "portugal": 13, "netherlands": 12,
}
CATEGORIES = {
    "breaking_news": ["transfer", "signing", "injury", "injured", "sacked",
                      "appointed", "deal", "confirmed", "official"],
    "match_recap":   ["match", "defeat", "victory", "win", "final score",
                      "goals", "result", "played"],
    "player_story":  ["career", "record", "milestone", "achievement", "story",
                      "biography", "history"],
    "viral_moment":  ["viral", "reaction", "controversy", "celebration",
                      "funny", "incredible", "unbelievable"],
    "football_facts": ["history", "fact", "statistic", "did you know",
                       "legend", "historical"],
}


class NewsFilter:

    def _parse_date(self, date_str):
        if not date_str:
            return None
        for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z",
                    "%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S GMT"):
            try:
                return datetime.strptime(date_str, fmt)
            except Exception:
                pass
        return None

    def _recency_score(self, date_str):
        dt = self._parse_date(date_str)
        if not dt:
            return 5
        try:
            # Normalize to UTC for comparison
            if dt.tzinfo is None:
                now = datetime.now()
                age_h = (now - dt).total_seconds() / 3600
            else:
                now = datetime.now(tz=timezone.utc)
                dt_utc = dt.astimezone(timezone.utc)
                age_h = (now - dt_utc).total_seconds() / 3600
        except Exception:
            return 5
        if age_h <= 3:
            return 25
        elif age_h <= 12:
            return 18
        elif age_h <= 24:
            return 10
        return 2

    def score_story(self, story):
        text = (story.get("title", "") + " " + story.get("summary", "")).lower()
        score = 0
        for kw, pts in HIGH_KW.items():
            if kw in text:
                score += pts
        for player, pts in POPULAR_PLAYERS.items():
            if player in text:
                score += pts
        for team, pts in POPULAR_TEAMS.items():
            if team in text:
                score += pts
        score += self._recency_score(story.get("published", ""))
        return score

    def categorize(self, story):
        text = (story.get("title", "") + " " + story.get("summary", "")).lower()
        for cat, keywords in CATEGORIES.items():
            if any(kw in text for kw in keywords):
                return cat
        return "general"

    def filter_and_rank(self, stories, count=5):
        """Score, categorize, and return top N with category diversity."""
        logger.info(f"\n🎯 STEP 1b: AI News Filtering ({len(stories)} stories)...")
        scored = []
        for story in stories:
            s = self.score_story(story)
            cat = self.categorize(story)
            scored.append({**story, "_score": s, "_category": cat})

        scored.sort(key=lambda x: x["_score"], reverse=True)

        # Max 2 per category to ensure diversity
        cat_count = {}
        ranked = []
        for story in scored:
            cat = story["_category"]
            if cat_count.get(cat, 0) < 2:
                ranked.append(story)
                cat_count[cat] = cat_count.get(cat, 0) + 1
            if len(ranked) >= count:
                break

        # Fill remaining slots if diversity constraint left gaps
        if len(ranked) < count:
            for story in scored:
                if story not in ranked:
                    ranked.append(story)
                if len(ranked) >= count:
                    break

        for i, s in enumerate(ranked, 1):
            logger.info(f"  {i}. [{s['_category']}] score={s['_score']} | {s['title'][:60]}")

        return ranked

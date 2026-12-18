"""One plan per day for ALL sites: 2-3 articles in total, spread over the sites by picking tools at random.

Tools nobody has written about yet go first (random order among them), then the rest (random order). The result is
how many articles each site writes today. It is saved in data/daily_plan.json, so the catch-up runs later that day
use the same numbers instead of drawing again.

    python -m src.daily_plan        # prints {"denwix": 2, "my-site": 1} and saves it
"""
from __future__ import annotations

import json
import random
import sys

from .common import ROOT, list_sites, load_settings, local_now, read_json, write_json
from .duplicate_detector import DuplicateDetector

PLAN_PATH = ROOT / "data" / "daily_plan.json"


def site_root(slug: str):
    return ROOT if slug == "denwix" else ROOT / "sites" / slug


def candidates(slug: str) -> list[tuple[str, dict]]:
    """Every (site, tool) that site could write about today (not on cooldown, enough page text)."""
    settings = load_settings(site=slug)
    data = site_root(slug) / "data"
    tools_db = read_json(data / "tools.json", {})
    if not tools_db.get("tools"):
        # Not scanned yet (new site): its job scans first, so count it as a few new tools to pick from.
        return [(slug, {"name": f"{slug} (not scanned yet)", "last_article_date": ""})] * 3
    history = read_json(data / "history.json", {"articles": []})
    pool = {}
    for key in ("tools", "site_articles", "other_pages"):
        pool.update(tools_db.get(key, {}))
    picks = DuplicateDetector(settings, history, []).pick(pool, len(pool), settings["articles"]["angles"], random.Random(0))
    return [(slug, tool) for tool, _ in picks]


def make_plan(sites: list[str], total: int, rng: random.Random) -> dict[str, int]:
    pool = [c for s in sites for c in candidates(s)]
    rng.shuffle(pool)
    pool.sort(key=lambda c: bool(c[1].get("last_article_date")))  # stable: new tools first, still shuffled
    plan = {s: 0 for s in sites}
    for slug, _ in pool[:total]:
        plan[slug] += 1
    return plan


def todays_plan(sites: list[str] | None = None) -> dict[str, int]:
    settings = load_settings(site="denwix")
    today = local_now(settings).date().isoformat()
    saved = read_json(PLAN_PATH, {})
    if saved.get("date") == today:
        return saved["plan"]
    sites = sites if sites is not None else [s for s in list_sites() if load_settings(site=s).get("enabled", True)]
    cfg = settings.get("daily_total", {"min": 2, "max": 3})
    rng = random.Random()
    plan = make_plan(sites, rng.randint(int(cfg["min"]), int(cfg["max"])), rng)
    write_json(PLAN_PATH, {"date": today, "plan": plan})
    return plan


if __name__ == "__main__":
    json.dump(todays_plan(), sys.stdout)
    print()

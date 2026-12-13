"""One designed Mastodon post a day that links straight to a Denwix tool page.

The tool is the one promoted least recently. Gemini writes a short, original hook and three benefit lines
from the scanned facts (never the page's own sentences); without Gemini the post is built from the facts.
The page's own preview card (title, image) shows under the post.
"""
from __future__ import annotations

import json
import logging
import re

from .common import local_now, utc_now_iso
from .syndication import Mastodon, clip

log = logging.getLogger("promo")

PROMPT = """Write a short social media post that invites people to try a free online tool.
Use ONLY these facts. Do not invent numbers, features or claims. Do not copy sentences from the facts; use your own words.
Tool: {name}
Facts:
{facts}

Return JSON only: {{"hook": "one friendly sentence, max 110 characters, no hashtags, no emoji",
"points": ["three short benefits, max 70 characters each, no emoji"],
"hashtags": ["three relevant one-word hashtags without #, CamelCase"]}}"""


def pick_tool(tools_db: dict, history: dict, settings: dict) -> dict | None:
    done = {p.get("url"): p.get("date", "") for p in history.get("daily_promos", [])}
    tools = [t for t in tools_db.get("tools", {}).values()
             if t.get("url") and t.get("name") and len(t.get("summary", "")) >= 200]
    if not tools:
        return None
    # never promoted first, then the longest ago; ties broken by name for a stable order
    return sorted(tools, key=lambda t: (done.get(t["url"], ""), t["name"]))[0]


def facts_for(tool: dict) -> str:
    parts = [tool.get("meta_description", ""), tool.get("description", "")] + list(tool.get("features", []) or [])[:6]
    parts.append(tool.get("summary", "")[:600])
    return "\n".join(f"- {p}" for p in parts if p)


def write_copy(tool: dict, writer) -> dict:
    fallback = {"hook": clip(tool.get("meta_description") or tool.get("description", ""), 110),
                "points": [clip(f, 70) for f in (tool.get("features") or [])[:3]],
                "hashtags": ["FreeTools", "WebTools", "Denwix"]}
    if writer is None:
        return fallback
    try:
        text = writer._call(PROMPT.format(name=tool["name"], facts=facts_for(tool)))
        data = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
        hook = clip(str(data.get("hook", "")), 120)
        points = [clip(str(p), 75) for p in data.get("points", [])][:3]
        tags = [re.sub(r"[^A-Za-z0-9]", "", str(h)) for h in data.get("hashtags", [])][:3]
        if hook and len(points) >= 2:
            return {"hook": hook, "points": points, "hashtags": [t for t in tags if t] or fallback["hashtags"]}
    except Exception as exc:  # noqa: BLE001
        log.warning("Promo copy from Gemini failed (%s); using the scanned facts", exc.__class__.__name__)
    return fallback


def promo_text(tool: dict, copy: dict, limit: int = 490) -> str:
    icons = ["⚡", "🔒", "🎯"]
    for count in (3, 2, 1, 0):
        lines = [f"🧰 {tool['name']}: free on Denwix", copy["hook"],
                 "\n".join(f"{icons[i]} {p}" for i, p in enumerate(copy["points"][:count])),
                 f"👉 Try it now: {tool['url']}",
                 "No sign-up needed.",
                 " ".join("#" + h for h in copy["hashtags"])]
        text = "\n\n".join(x for x in lines if x)
        if len(text) <= limit:
            return text
    return clip(f"🧰 {tool['name']}: free on Denwix\n\n👉 {tool['url']}", limit)


def post_daily_promo(settings: dict, tools_db: dict, history: dict, get_writer=None) -> None:
    cfg = settings["publishing"].get("syndication", {})
    if not cfg.get("daily_tool_post", True):
        return
    mastodon = Mastodon()
    if not mastodon.available():
        return
    today = local_now(settings).strftime("%Y-%m-%d")
    promos = history.setdefault("daily_promos", [])
    if any(p.get("date") == today and p.get("status") == "published" for p in promos):
        return
    if sum(1 for p in promos if p.get("date") == today) >= 3:
        return  # failed three times today; try again tomorrow
    tool = pick_tool(tools_db, history, settings)
    if tool is None:
        return
    writer = None
    if get_writer is not None:
        try:
            writer = get_writer()
        except Exception:  # noqa: BLE001
            writer = None
    copy = write_copy(tool, writer)
    text = promo_text(tool, copy)
    res = mastodon.publish({"title": tool["name"], "description": "", "tags": [], "link": tool["url"],
                            "tool_url": tool["url"], "cover_url": "", "takeaways": [], "text": text})
    promos.append({"date": today, "url": tool["url"], "name": tool["name"], "status": res.status,
                   "post_url": res.url, "reason": res.reason or None, "at": utc_now_iso()})
    if res.success:
        log.info("Daily tool post on Mastodon: %s -> %s", tool["name"], res.url)
    else:
        log.warning("Daily tool post failed: %s", res.reason)

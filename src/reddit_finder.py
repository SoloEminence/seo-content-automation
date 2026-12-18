"""Finds Reddit threads where someone has a problem one of the site's tools solves, and drafts a reply.

Nothing is posted: Reddit gives no new API access, and an automated link drop is spam. The threads and drafts go
to sites/<slug>/reddit-opportunities.md (Denwix: reddit-opportunities.md) for a person to read and answer by hand.
Search runs through Gemini with Google Search grounding, so it needs no Reddit credentials.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import timedelta

from .gemini_writer import DASHES
from .common import DATA_DIR, SITE_NAME, SITE_ROOT, parse_iso, read_json, utc_now, utc_now_iso, write_json

log = logging.getLogger("reddit")

QUEUE_PATH = DATA_DIR / "reddit_queue.json"
DIGEST_PATH = SITE_ROOT / "reddit-opportunities.md"
THREAD_RE = re.compile(r"^https://(?:www\.|old\.)?reddit\.com/r/([A-Za-z0-9_]+)/comments/([a-z0-9]+)(?:/[^\s?#]*)?", re.I)

PROMPT = """Search the web for Reddit threads from the last {days} days where someone asks for help with a problem that
this free tool solves. Only real threads on reddit.com that you found in the search results; never make up a URL.
Skip threads in subreddits that ban self-promotion or links, threads that are already solved, and NSFW threads.

TOOL: {name}
URL: {url}
WHAT IT DOES: {summary}

For each thread (at most {limit}) write a reply a helpful expert would post: answer the question itself in 2-5 short
sentences first, so the reply helps even without the link. Then mention the tool once, as one option, with its URL
and the disclosure "(disclosure: I run {site})". Write like a real person: plain words, no hype, no marketing words,
no emojis, no em dashes, no "Great question", no "I hope this helps".

Answer with JSON only: {{"threads": [{{"url": "...", "title": "...", "problem": "one sentence", "reply": "..."}}]}}
If you find no fitting thread, answer {{"threads": []}}."""


def clean_url(url: str) -> str | None:
    m = THREAD_RE.match((url or "").strip())
    return f"https://www.reddit.com/r/{m.group(1)}/comments/{m.group(2).lower()}/" if m else None


def parse_threads(text: str) -> list[dict]:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        data = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return []
    out = []
    for t in data.get("threads") or []:
        url = clean_url(t.get("url", "")) if isinstance(t, dict) else None
        if url and t.get("reply"):
            out.append({"url": url, "subreddit": THREAD_RE.match(url).group(1), "title": str(t.get("title", ""))[:200],
                        "problem": str(t.get("problem", ""))[:300], "reply": DASHES.sub(", ", str(t["reply"])).strip()})
    return out


def search_config():
    from google.genai import types

    return types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())], temperature=0.4)


def find_threads(settings: dict, tools_db: dict, get_writer, config=None) -> int:
    """Check a few tools (the ones checked longest ago), add new threads to the queue, rewrite the digest."""
    cfg = settings.get("reddit", {})
    if not cfg.get("enabled"):
        return 0
    queue = read_json(QUEUE_PATH, {"threads": [], "checked": {}})
    today = utc_now().date().isoformat()
    if queue.get("last_run") == today:
        return 0  # once a day is enough; catch-up runs skip it
    tools = [t for t in tools_db.get("tools", {}).values() if t.get("kind", "tool") == "tool" and len(t.get("summary") or "") >= 100]
    tools.sort(key=lambda t: queue["checked"].get(t["url"], ""))
    known = {t["url"] for t in queue["threads"]}
    writer, added = get_writer(), 0
    for tool in tools[: int(cfg.get("tools_per_run", 2))]:
        prompt = PROMPT.format(days=cfg.get("max_age_days", 30), limit=cfg.get("threads_per_tool", 3), name=tool["name"],
                               url=tool["url"], summary=(tool.get("summary") or "")[:800], site=SITE_NAME)
        try:
            found = parse_threads(writer._call(prompt, config or search_config()))
        except Exception as exc:  # noqa: BLE001 - one tool failing never stops the run
            if "403" in str(exc) or "PERMISSION_DENIED" in str(exc):
                log.warning("Reddit search skipped today: Google Search in Gemini needs billing on this API key's "
                            "project (https://aistudio.google.com/billing), or set reddit.enabled to false")
                break
            log.exception("Reddit search failed for %s", tool.get("name"))
            continue
        queue["checked"][tool["url"]] = utc_now_iso()
        for t in found:
            if t["url"] in known or tool["url"] not in t["reply"]:
                continue
            known.add(t["url"])
            queue["threads"].append({**t, "tool": tool["name"], "tool_url": tool["url"], "found_at": utc_now_iso(), "status": "new"})
            added += 1
    queue["last_run"] = today
    write_json(QUEUE_PATH, queue)
    write_digest(queue, int(cfg.get("max_age_days", 30)))
    log.info("Reddit: %d new threads to answer", added)
    return added


def write_digest(queue: dict, days: int) -> None:
    cutoff = utc_now() - timedelta(days=days)
    fresh = [t for t in reversed(queue["threads"]) if t.get("status") == "new"
             and (parse_iso(t.get("found_at")) or utc_now()) >= cutoff]
    lines = [f"# Reddit threads to answer ({SITE_NAME})", "",
             "Found automatically; nothing was posted. Before replying: open the thread, check it is real and still open,",
             "read the subreddit rules, and edit the draft so it sounds like you. To hide a thread, set its `status` to",
             "`done` or `skip` in `data/reddit_queue.json`.", ""]
    if not fresh:
        lines.append("Nothing new yet.")
    for t in fresh:
        lines += [f"## r/{t['subreddit']}: {t['title'] or t['url']}", "",
                  f"- Thread: {t['url']}", f"- Problem: {t['problem']}", f"- Tool: [{t['tool']}]({t['tool_url']})",
                  f"- Found: {t['found_at'][:10]}", "", "Draft reply:", "", "> " + t["reply"].replace("\n", "\n> "), ""]
    DIGEST_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

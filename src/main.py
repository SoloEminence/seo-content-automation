"""Entry point: scan -> plan -> write -> screenshot -> links -> save -> publish.

Usage:
    python -m src.main                 # normal daily run
    python -m src.main --dry-run       # generate articles + screenshots, never publish
    python -m src.main --count 1       # override how many articles to make
    python -m src.main --scan-only     # only refresh data/tools.json
"""
from __future__ import annotations

import argparse
import logging
import os
import random
import shutil
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse

from . import article_builder as ab
from .backlink_manager import BacklinkManager, LinkVerifier
from .common import (ARTICLES_DIR, HISTORY_PATH, LOGS_DIR, TOOLS_PATH, load_settings, local_now, read_json,
                     setup_logging, slugify, utc_now_iso, word_count, write_json)
from .duplicate_detector import DuplicateDetector, minhash
from .gemini_writer import GeminiError, GeminiWriter
from .devto_publisher import DevtoPublisher
from .medium_publisher import MediumPublisher
from .scanner import DenwixScanner, Fetcher
from .scheduler import plan

log = logging.getLogger("main")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Denwix content automation")
    p.add_argument("--dry-run", action="store_true", help="generate everything but do not publish")
    p.add_argument("--count", type=int, default=None, help="number of articles this run (default: daily plan)")
    p.add_argument("--scan-only", action="store_true", help="only scan the website")
    p.add_argument("--skip-scan", action="store_true", help="use the existing tools database")
    p.add_argument("--no-screenshots", action="store_true", help="skip Playwright (debugging only)")
    return p.parse_args(argv)


def step_summary(lines: list[str]) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


def run(argv=None) -> int:
    args = parse_args(argv)
    settings = load_settings()
    dry_run = args.dry_run or os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")
    log_path = setup_logging(settings.get("logging", {}).get("level", "INFO"))
    log.info("Run started (dry_run=%s) log=%s", dry_run, log_path.name)

    fetcher = Fetcher(settings)
    scanner = DenwixScanner(settings, fetcher)
    if not args.skip_scan:
        try:
            scanner.run()
        except Exception:  # noqa: BLE001
            log.exception("Website scan failed; continuing with the stored tools database")
    tools_db = read_json(TOOLS_PATH, {"tools": {}, "site_articles": {}})
    if args.scan_only:
        log.info("Scan-only run finished")
        return 0
    if not tools_db.get("tools"):
        log.error("No tools in data/tools.json; cannot write articles (website unreachable or blocked?)")
        return 2

    history = read_json(HISTORY_PATH, {"articles": []})
    history.setdefault("articles", [])
    site_titles = [a.get("title", "") for a in tools_db.get("site_articles", {}).values()]
    detector = DuplicateDetector(settings, history, site_titles)
    jobs = plan(settings, tools_db, history, detector, args.count, random.Random())
    if not jobs:
        log.info("Nothing to do this run")
        step_summary(["### Denwix content run", "", "Nothing to do (daily target reached or all tools on cooldown)."])
        return 0

    try:
        writer = GeminiWriter(settings)
    except GeminiError as exc:
        log.error("%s", exc)
        step_summary(["### Denwix content run", "", f"**Failed:** {exc}"])
        return 3

    host = urlparse(settings["site"]["base_url"]).netloc.lower()
    links = BacklinkManager(settings, tools_db, LinkVerifier(fetcher, host))
    destinations = settings["publishing"].get("destinations", [])
    factories = {"medium": MediumPublisher, "devto": DevtoPublisher}
    publishers = {} if dry_run else {d: factories[d](settings) for d in destinations if d in factories}
    shots_enabled = settings["screenshots"].get("enabled", True) and not args.no_screenshots

    summary = ["### Denwix content run", "", f"dry run: `{dry_run}`", "",
               "| Tool | Title | Words | Screenshots | Status |", "|---|---|---|---|---|"]
    created = 0
    capture_ctx = None
    if shots_enabled:
        try:
            from .screenshot_capture import ScreenshotCapture

            capture_ctx = ScreenshotCapture(settings).__enter__()
        except Exception:  # noqa: BLE001
            log.exception("Playwright browser failed to start; articles will be saved without screenshots")

    try:
        for index, (tool, angle) in enumerate(jobs):
            if index:
                time.sleep(settings["gemini"].get("request_spacing_seconds", 20))
            entry = process_one(settings, tool, angle, writer, links, detector, capture_ctx, publishers,
                                dry_run, history, tools_db)
            if entry:
                created += 1
                summary.append(f"| {tool['name']} | {entry['title']} | {entry['words']} | {entry['screenshots']} | "
                               f"{entry['status']} {' '.join(u for u in entry.get('urls', {}).values())} |")
            else:
                summary.append(f"| {tool['name']} | — | — | — | failed (see log) |")
    finally:
        if capture_ctx is not None:
            capture_ctx.__exit__(None, None, None)
        write_json(HISTORY_PATH, history)
        write_json(TOOLS_PATH, tools_db)

    reasons = {e.get("publish_reason") for e in history["articles"][-len(jobs):] if e.get("publish_reason")}
    if reasons:
        summary += ["", "**Publishing notes:**"] + [f"- {r}" for r in reasons]
    step_summary(summary)
    log.info("Run finished: %d/%d articles created", created, len(jobs))
    return 0 if created else 4


def process_one(settings, tool, angle, writer, links, detector, capture, publishers, dry_run,
                history, tools_db) -> dict | None:
    name = tool["name"]
    log.info("=== %s | angle: %s", name, angle)
    entry = {"id": uuid.uuid4().hex[:12], "tool_url": tool["url"], "tool_name": name, "angle": angle,
             "created_at": utc_now_iso(), "status": "failed", "dry_run": dry_run}
    article_dir: Path | None = None
    try:
        related = links.related_tools(tool)
        article = None
        for attempt in range(2):
            draft = writer.generate(tool, angle, related, detector.previous_titles())
            dup = detector.duplicate_title(draft["title"]) or detector.duplicate_content(draft["markdown"])
            if not dup:
                article = draft
                break
            log.warning("Draft '%s' too similar to '%s' (attempt %d)", draft["title"], dup, attempt + 1)
        if article is None:
            raise RuntimeError("could not produce a non-duplicate article")

        body, link_report = links.process(article["markdown"], tool)
        date = local_now(settings).strftime("%Y-%m-%d")
        tool_slug = slugify(urlparse(tool["url"]).path.strip("/") or name, 50)
        article_dir = ARTICLES_DIR / tool_slug / f"{date}-{slugify(article['title'], 60)}"
        if article_dir.exists():
            article_dir = article_dir.with_name(article_dir.name + "-" + entry["id"][:4])
        article_dir.mkdir(parents=True, exist_ok=True)

        shots: list[dict] = []
        if capture is not None:
            try:
                shots = capture.capture(tool["url"], name, article_dir)
            except Exception as exc:  # noqa: BLE001
                log.error("Screenshot capture failed for %s: %s", tool["url"], exc)
        body = ab.insert_screenshots(body, shots, name, article_dir, settings["screenshots"].get("embed_full_page", False))

        meta = {"title": article["title"], "subtitle": article["subtitle"], "description": article["meta_description"],
                "tags": article["tags"], "tool": name, "tool_url": tool["url"], "angle": angle,
                "generated_at": entry["created_at"], "words": word_count(body), "model": getattr(writer, "last_model", settings["gemini"]["model"])}
        article_md = ab.build_article_md(article, body, meta)
        a = settings["articles"]
        medium_md = ab.build_medium_md(article, body, a.get("ai_disclosure_text") if a.get("ai_disclosure", True) else None)
        problems = ab.check_article_format(article_md)
        if problems:
            raise RuntimeError("format check failed: " + "; ".join(problems))
        (article_dir / "article.md").write_text(article_md, encoding="utf-8")
        (article_dir / "medium.md").write_text(medium_md, encoding="utf-8")
        write_json(article_dir / "meta.json", {**meta, "links": link_report,
                                               "quality_warnings": article.get("quality_warnings", []),
                                               "screenshots": [{"file": Path(s["path"]).name, "alt": s["alt"]} for s in shots]})

        entry.update({"title": article["title"], "path": article_dir.relative_to(ARTICLES_DIR.parent).as_posix(),
                      "words": meta["words"], "screenshots": len(shots), "status": "generated",
                      "minhash": minhash(article["markdown"]), "tags": article["tags"]})

        disclosure = a.get("ai_disclosure_text") if a.get("ai_disclosure", True) else None
        if dry_run:
            entry["publish_reason"] = "dry run: publishing skipped"
        elif not publishers:
            entry["publish_reason"] = "no publishing destination enabled in settings"
        else:
            results, reasons, urls = {}, [], {}
            for dest, pub in publishers.items():
                if dest == "medium":
                    res = pub.publish(article["title"], medium_md, article["tags"], article_dir)
                else:
                    body_out = body.strip() + (f"\n\n---\n\n*{disclosure}*\n" if disclosure else "\n")
                    res = pub.publish(article["title"], body_out, article["tags"], article["meta_description"])
                results[dest] = {"status": res.status, "url": res.url, "id": res.post_id, "reason": res.reason or None,
                                 "publish_status": res.details.get("publishStatus")}
                if res.success:
                    urls[dest] = res.url
                else:
                    reasons.append(f"{dest}: {res.reason}")
                    log.warning("Not published to %s: %s", dest, res.reason)
            entry["destinations"] = results
            entry["urls"] = urls
            entry["publish_reason"] = "; ".join(reasons) or None
            public = [d for d, r in results.items() if r["status"] == "published" and r["publish_status"] in ("public", "unlisted")]
            if public:
                entry.update({"status": "published", "published_at": utc_now_iso()})
                if "medium" in urls:
                    entry["medium_url"] = urls["medium"]
            elif urls:
                entry["status"] = "draft_created"
            elif any(r["status"] == "failed" for r in results.values()):
                entry["status"] = "publish_failed"
            else:
                entry["status"] = "publish_unavailable"

        rec = next((tools_db[k][tool["url"]] for k in ("tools", "site_articles", "other_pages")
                    if tool["url"] in tools_db.get(k, {})), None)
        if rec is not None:
            rec["last_article_date"] = entry["created_at"]
            rec["article_count"] = rec.get("article_count", 0) + 1
            rec["publication_status"] = "published" if entry["status"] == "published" else "article_generated"
        return entry
    except Exception as exc:  # noqa: BLE001
        log.exception("Article for %s failed: %s", name, exc)
        entry["error"] = str(exc)[:500]
        if article_dir and article_dir.exists() and not (article_dir / "article.md").exists():
            shutil.rmtree(article_dir, ignore_errors=True)
        return None
    finally:
        history["articles"].append(entry)


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()

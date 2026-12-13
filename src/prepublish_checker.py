"""Pre-publish checker: verifies everything about a finished article before it goes live.

Errors block publishing; warnings are logged and stored in meta.json.
"""
from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

import requests

from .common import word_count
from .duplicate_detector import title_similarity

log = logging.getLogger("checker")

PLACEHOLDERS = re.compile(r"\[insert|lorem ipsum|\bTODO\b|\bTBD\b|as an ai\b|\[\[|@@IMG|\{\{|\}\}", re.I)
IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
LINK_RE = re.compile(r"(?<!!)\[([^\]\n]+)\]\(([^)\s]+)\)")


@dataclass
class CheckReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checked: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict:
        return {"ok": self.ok, "errors": self.errors, "warnings": self.warnings, "checked": self.checked}


def url_ok(url: str, want_image: bool = False, session: requests.Session | None = None,
           tries: int = 3, sleep: Callable[[float], None] = time.sleep) -> bool:
    session = session or requests
    for attempt in range(tries):
        try:
            resp = session.get(url, timeout=30, stream=True, headers={"User-Agent": "DenwixSeoChecker/1.0"})
            ctype = resp.headers.get("Content-Type", "")
            resp.close()
            if resp.status_code == 200 and (not want_image or ctype.startswith("image/")):
                return True
        except requests.RequestException:
            pass
        if attempt < tries - 1:
            sleep(10)
    return False


def check_article(*, settings: dict, title: str, description: str, tags: list[str], body: str,
                  article_dir: Path, host: str, link_ok: Callable[[str], bool],
                  image_ok: Callable[[str], bool], cover_url: str = "", own_titles: list[str] | None = None,
                  disclosure: str | None = None) -> CheckReport:
    """`body` is the exact markdown that will be sent (image URLs already absolute when hosted)."""
    a = settings["articles"]
    r = CheckReport()

    # Title, description, tags
    r.checked.append("title/description/tags")
    if not 20 <= len(title) <= 128:
        r.errors.append(f"title length {len(title)} (needs 20-128)")
    if not description:
        r.warnings.append("no meta description")
    if not tags:
        r.errors.append("no tags")
    for own in own_titles or []:
        if title_similarity(title, own) >= 0.8:
            r.errors.append(f"already published a post with a near-identical title: {own}")
            break

    # Length and structure
    r.checked.append("length/structure")
    words = word_count(body)
    if words < a["min_words"] * 0.75:
        r.errors.append(f"too short: {words} words")
    elif words > a["max_words"] * 1.3:
        r.warnings.append(f"long: {words} words")
    h2 = re.findall(r"^##\s+(.+)$", body, re.M)
    if len(h2) < 4:
        r.errors.append(f"only {len(h2)} sections")
    if not any(re.search(r"faq|frequently asked|questions", h, re.I) for h in h2):
        r.warnings.append("no FAQ section")
    if not any(re.search(r"conclusion|final|wrapping up|summary|bottom line|takeaway", h, re.I) for h in h2):
        r.warnings.append("no conclusion section")
    if not re.search(r"^\|.*\|\s*\n\|\s*:?-{3,}", body, re.M):
        r.warnings.append("no table")
    if re.search(r"^#\s", body, re.M):
        r.errors.append("body contains an H1")
    if body.count("```") % 2:
        r.errors.append("unclosed code block")
    m = PLACEHOLDERS.search(body)
    if m:
        r.errors.append(f"placeholder or leftover marker: '{m.group(0)}'")
    if disclosure and disclosure not in body:
        r.errors.append("AI-assistance disclosure missing")

    # Images
    r.checked.append("images")
    images = IMAGE_RE.findall(body)
    if not images:
        r.warnings.append("no screenshots in the article")
    if re.search(r"!\[[^\]]*\]\([^)]*\)\s*\n(\*[^\n]*\*\s*\n)?\s*!\[", body):
        r.errors.append("two screenshots placed back to back")
    for alt, src in images:
        if not alt.strip() or len(alt) > 125:
            r.errors.append(f"bad alt text for {src}")
        if src.startswith("http"):
            if not image_ok(src):
                r.errors.append(f"image not reachable: {src}")
        elif not (article_dir / src).exists():
            r.errors.append(f"image file missing: {src}")
    if cover_url and not image_ok(cover_url):
        r.errors.append(f"cover image not reachable: {cover_url}")

    # Links
    r.checked.append("links")
    links = LINK_RE.findall(body)
    if not any(urlparse(u).netloc.lower() == host for _, u in links):
        r.errors.append("no link to Denwix")
    for anchor, url in links:
        if urlparse(url).netloc.lower() != host:
            r.errors.append(f"non-Denwix link: {url}")
        elif not link_ok(url):
            r.errors.append(f"dead link: {url}")
    if len(links) > a.get("max_links_per_article", 5) + 1:
        r.warnings.append(f"{len(links)} links")

    for e in r.errors:
        log.error("Check failed: %s", e)
    for w in r.warnings:
        log.info("Check note: %s", w)
    log.info("Pre-publish check %s (%d errors, %d warnings)", "PASSED" if r.ok else "FAILED", len(r.errors), len(r.warnings))
    return r

"""Denwix website scanner.

Discovers pages from the sitemap (or homepage links as a fallback), respects
robots.txt and a polite crawl delay, and stores what each tool page really says
about itself. Nothing is invented: every field comes from the page HTML.
"""
from __future__ import annotations

import logging
import re
import time
from typing import Any, Callable
from urllib import robotparser
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .common import TOOLS_PATH, parse_iso, read_json, utc_now, utc_now_iso, write_json

log = logging.getLogger("scanner")

SKIP_EXTENSIONS = re.compile(r"\.(xml|xsl|jpg|jpeg|png|gif|webp|avif|svg|ico|pdf|zip|mp4|mp3|css|js|txt|json)$", re.I)
INTERACTIVE_SELECTOR = (
    "textarea, select, canvas, [contenteditable='true'], input[type=file], input[type=text], "
    "input[type=url], input[type=number], input[type=range], input[type=color], input:not([type]), button"
)
FEATURE_HEADING = re.compile(r"feature|what (you|it) can|why use|benefit|how (it|to)|key|capabilit|use case", re.I)


class Fetcher:
    """Polite HTTP client: fixed delay between requests, honours 429/503 Retry-After."""

    def __init__(self, settings: dict, session: requests.Session | None = None, sleep: Callable[[float], None] = time.sleep):
        site = settings["site"]
        self.user_agent = site["user_agent"]
        self.timeout = site.get("request_timeout", 25)
        self.delay = float(site.get("crawl_delay_seconds", 2))
        self.max_retries = int(site.get("max_retries", 3))
        self.sleep = sleep
        self.session = session or requests.Session()
        self.session.headers.update({
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en",
        })
        self._last = 0.0

    def get(self, url: str) -> requests.Response | None:
        for attempt in range(1, self.max_retries + 1):
            wait = self.delay - (time.monotonic() - self._last)
            if wait > 0:
                self.sleep(wait)
            self._last = time.monotonic()
            try:
                resp = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            except requests.RequestException as exc:
                log.warning("GET %s failed (attempt %d/%d): %s", url, attempt, self.max_retries, exc.__class__.__name__)
                self.sleep(min(60, 5 * attempt))
                continue
            if resp.status_code in (429, 502, 503, 504):
                ra = resp.headers.get("Retry-After", "")
                pause = min(int(ra) if ra.isdigit() else 15 * attempt, 120)
                log.warning("GET %s -> %d, backing off %ss", url, resp.status_code, pause)
                self.sleep(pause)
                continue
            return resp
        log.error("GET %s gave up after %d attempts", url, self.max_retries)
        return None


def clean_tool_name(raw: str) -> str:
    raw = re.sub(r"\s+", " ", raw or "").strip()
    first = re.split(r"\s+(?:\||–|—|-|::)\s+", raw, maxsplit=1)[0].strip()
    if len(first) >= 3:
        raw = first
    return raw.strip(" -|")


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip()


def tool_name_from(h1, title: str) -> str:
    """H1s often carry a tagline in a child element ("PNG to JPG Converter <span>Lighter files</span>"):
    prefer the H1's own text, then the cleaned <title>, then the whole H1."""
    title_name = clean_tool_name(title)
    if h1 is None:
        return title_name
    full = _text(h1)
    if title_name and full.lower().startswith(title_name.lower()):
        return title_name
    own = re.sub(r"\s+", " ", " ".join(s for s in h1.find_all(string=True, recursive=False))).strip()
    if len(own) >= 3:
        return clean_tool_name(own)
    first_child = h1.find(True)
    if first_child is not None and len(_text(first_child)) >= 3:
        return clean_tool_name(_text(first_child))
    return clean_tool_name(full) or title_name


def extract_page(url: str, html: str, blog_patterns: list[str] | None = None) -> dict[str, Any]:
    """Pull the facts we are allowed to write about out of one page."""
    soup = BeautifulSoup(html, "html.parser")
    title = _text(soup.title) if soup.title else ""
    meta = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    meta_desc = (meta.get("content") or "").strip() if meta else ""
    og_type = soup.find("meta", attrs={"property": "og:type"})
    canonical_tag = soup.find("link", attrs={"rel": "canonical"})
    canonical = urljoin(url, canonical_tag["href"]) if canonical_tag and canonical_tag.get("href") else url

    main = soup.find("main") or soup.find(attrs={"role": "main"}) or soup.body or soup
    for tag in main.find_all(["script", "style", "noscript", "template", "nav", "header", "footer"]):
        tag.decompose()

    h1 = main.find("h1") or soup.find("h1")
    name = tool_name_from(h1, title)

    interactive = [
        el for el in main.select(INTERACTIVE_SELECTOR)
        if not el.find_parent(attrs={"role": "search"}) and el.get("type") not in ("search", "hidden", "submit")
        and not el.find_parent("form", attrs={"role": "search"})
    ]
    path = urlparse(url).path
    is_blog = any(re.search(p, path) for p in (blog_patterns or [])) or (
        og_type is not None and (og_type.get("content") or "").lower() == "article" and len(interactive) < 2
    )
    if is_blog:
        kind = "article"
    elif interactive:
        kind = "tool"
    else:
        kind = "page"

    for tag in main.find_all(["aside", "form", "svg"]):
        tag.decompose()

    headings = [_text(h) for h in main.find_all(["h2", "h3"]) if _text(h)][:30]

    features: list[str] = []
    for lst in main.find_all(["ul", "ol"]):
        prev = lst.find_previous(["h2", "h3", "h4"])
        items = [_text(li) for li in lst.find_all("li", recursive=False)]
        items = [i for i in items if 12 <= len(i) <= 220]
        if not items:
            continue
        if prev is not None and FEATURE_HEADING.search(_text(prev)):
            features = items + features  # lists under "features"-like headings first
        else:
            features.extend(items)
    seen: set[str] = set()
    features = [f for f in features if not (f.lower() in seen or seen.add(f.lower()))][:15]

    paragraphs = [_text(p) for p in main.find_all("p")]
    summary = ""
    for para in paragraphs:
        if len(para) < 40:
            continue
        if len(summary) + len(para) > 3000:
            break
        summary += para + "\n"

    return {
        "name": name,
        "url": url,
        "canonical": canonical,
        "title": title,
        "meta_description": meta_desc,
        "description": meta_desc or (paragraphs[0] if paragraphs else ""),
        "features": features,
        "headings": headings,
        "summary": summary.strip(),
        "kind": kind,
        "interactive_elements": len(interactive),
    }


class DenwixScanner:
    def __init__(self, settings: dict, fetcher: Fetcher | None = None, tools_path=TOOLS_PATH):
        self.settings = settings
        site = settings["site"]
        self.base = site["base_url"].rstrip("/") + "/"
        self.host = urlparse(self.base).netloc
        self.fetcher = fetcher or Fetcher(settings)
        self.tools_path = tools_path
        self.lang_prefixes = set(site.get("exclude_language_prefixes", []))
        self.exclude = [re.compile(p, re.I) for p in site.get("exclude_path_patterns", [])]
        self.blog_patterns = site.get("blog_path_patterns", [])
        self.robots = robotparser.RobotFileParser()
        self.sitemaps: list[str] = []
        self.robots_blocked = False

    # ---- robots -----------------------------------------------------
    def load_robots(self) -> None:
        url = self.base + "robots.txt"
        resp = self.fetcher.get(url)
        if resp is None:
            log.warning("robots.txt unreachable; treating everything as allowed except our exclusions")
            self.robots.parse([])
        elif resp.status_code in (401, 403):
            log.error("robots.txt returned %d (access denied, maybe a firewall). Not crawling.", resp.status_code)
            self.robots.disallow_all = True
            self.robots_blocked = True
        elif resp.status_code >= 400:
            self.robots.parse([])
        else:
            self.robots.parse(resp.text.splitlines())
            self.sitemaps = list(self.robots.site_maps() or [])
            delay = self.robots.crawl_delay(self.fetcher.user_agent)
            if delay and float(delay) > self.fetcher.delay:
                log.info("robots.txt Crawl-delay %s s is respected", delay)
                self.fetcher.delay = float(delay)

    def allowed(self, url: str) -> bool:
        return self.robots.can_fetch(self.fetcher.user_agent, url)

    # ---- discovery --------------------------------------------------
    def normalize(self, url: str) -> str | None:
        url = urldefrag(url.strip())[0]
        p = urlparse(url)
        if p.scheme not in ("http", "https") or p.netloc != self.host or p.query:
            return None
        path = p.path or "/"
        if SKIP_EXTENSIONS.search(path):
            return None
        if not path.endswith("/"):
            path += "/"
        return f"https://{self.host}{path}"

    def is_relevant(self, url: str) -> bool:
        path = urlparse(url).path
        first = path.strip("/").split("/")[0] if path.strip("/") else ""
        if first in self.lang_prefixes:
            return False
        return not any(rx.search(path) for rx in self.exclude)

    @staticmethod
    def parse_sitemap(xml: str) -> tuple[list[str], list[str]]:
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
        if "<sitemapindex" in xml:
            return locs, []
        return [], locs

    def discover(self) -> list[str]:
        queue = self.sitemaps or [self.base + "wp-sitemap.xml", self.base + "sitemap.xml"]
        seen_maps: set[str] = set()
        urls: list[str] = []
        while queue and len(seen_maps) < 50:
            sm = queue.pop(0)
            if sm in seen_maps:
                continue
            seen_maps.add(sm)
            if re.search(r"(users|author|taxonom|category|tag)", sm, re.I):
                continue
            resp = self.fetcher.get(sm)
            if resp is None or resp.status_code != 200:
                continue
            children, locs = self.parse_sitemap(resp.text)
            queue.extend(children)
            urls.extend(locs)
            if urls and not self.sitemaps and sm.endswith("wp-sitemap.xml"):
                break
        if not urls:
            log.info("No sitemap URLs found; falling back to homepage links")
            resp = self.fetcher.get(self.base)
            if resp is not None and resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                urls = [urljoin(self.base, a["href"]) for a in soup.find_all("a", href=True)]
        result: list[str] = []
        for raw in urls:
            norm = self.normalize(raw)
            if norm and norm not in result and self.is_relevant(norm):
                result.append(norm)
        log.info("Discovered %d relevant URLs", len(result))
        return result

    # ---- main -------------------------------------------------------
    def load_db(self) -> dict:
        db = read_json(self.tools_path, {})
        db.setdefault("tools", {})
        db.setdefault("site_articles", {})
        return db

    def run(self) -> dict:
        db = self.load_db()
        self.load_robots()
        if self.robots_blocked:
            db["last_scan_error"] = "robots.txt access denied"
            write_json(self.tools_path, db)
            return db
        urls = self.discover()
        if not urls:
            log.error("Discovery returned no URLs; keeping existing tools database (%d tools)", len(db["tools"]))
            db["last_scan_error"] = "no urls discovered"
            write_json(self.tools_path, db)
            return db

        site = self.settings["site"]
        rescan_days = site.get("rescan_after_days", 7)
        budget = site.get("max_pages_per_run", 60)
        now = utc_now()
        url_set = set(urls)
        for rec in list(db["tools"].values()) + list(db["site_articles"].values()):
            rec["in_sitemap"] = rec["url"] in url_set

        # New pages first, then the stalest ones.
        def age_key(u: str) -> str:
            rec = db["tools"].get(u) or db["site_articles"].get(u) or db.get("other_pages", {}).get(u)
            return rec.get("last_scanned", "") if rec else ""

        scanned = 0
        for url in sorted(urls, key=age_key):
            if scanned >= budget:
                break
            existing = db["tools"].get(url) or db["site_articles"].get(url) or db.get("other_pages", {}).get(url)
            last = parse_iso(existing.get("last_scanned")) if existing else None
            if last and (now - last).days < rescan_days:
                continue
            if not self.allowed(url):
                log.info("robots.txt disallows %s; skipped", url)
                continue
            resp = self.fetcher.get(url)
            scanned += 1
            if resp is None:
                continue
            if resp.status_code != 200 or "html" not in resp.headers.get("Content-Type", "text/html"):
                log.warning("Skip %s: HTTP %s", url, resp.status_code)
                if url in db["tools"]:
                    db["tools"][url]["last_http_status"] = resp.status_code
                continue
            info = extract_page(url, resp.text, self.blog_patterns)
            info["last_scanned"] = utc_now_iso()
            info["in_sitemap"] = True
            info["last_http_status"] = 200
            if info["kind"] == "tool":
                prev = db["tools"].get(url, {})
                info["publication_status"] = prev.get("publication_status", "not_published")
                info["last_article_date"] = prev.get("last_article_date")
                info["article_count"] = prev.get("article_count", 0)
                db["tools"][url] = info
            elif info["kind"] == "article":
                db["site_articles"][url] = {k: info[k] for k in ("name", "url", "title", "meta_description", "headings", "last_scanned", "in_sitemap")}
            else:
                db.setdefault("other_pages", {})[url] = {"url": url, "title": info["title"], "last_scanned": info["last_scanned"]}
        db["last_scan"] = utc_now_iso()
        db.pop("last_scan_error", None)
        write_json(self.tools_path, db)
        log.info("Scan done: %d pages fetched, %d tools, %d site articles", scanned, len(db["tools"]), len(db["site_articles"]))
        return db

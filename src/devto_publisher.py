"""DEV Community (dev.to) publishing through its official, documented API.

Docs: https://developers.forem.com/api/v1  (POST /api/articles with an `api-key` header).
The key comes from dev.to/settings/extensions and is stored as the DEVTO_API_KEY secret.
An article counts as published only when the API answers 201 with the post URL.
The API cannot upload images: screenshots are linked from `image_base_url` (a public
URL that serves this repository's files) or left out when none is configured.
"""
from __future__ import annotations

import logging
import os
import re
import time
from typing import Callable

import requests

from .medium_publisher import PublishResult

log = logging.getLogger("devto")

API = "https://dev.to/api"
IMAGE_WITH_CAPTION = re.compile(r"!\[([^\]]*)\]\((screenshots/[^)\s]+)\)(\n\*[^\n]*\*)?")


def devto_tags(tags: list[str], limit: int = 4) -> list[str]:
    out: list[str] = []
    for tag in tags:
        clean = re.sub(r"[^a-z0-9]", "", tag.lower())[:30]
        if clean and clean not in out:
            out.append(clean)
    return out[:limit]


def prepare_body(markdown: str, image_base_url: str) -> str:
    base = image_base_url.rstrip("/")

    def swap(m: re.Match) -> str:
        if not base:
            return ""
        return f"![{m.group(1)}]({base}/{m.group(2)}){m.group(3) or ''}"

    return re.sub(r"\n{3,}", "\n\n", IMAGE_WITH_CAPTION.sub(swap, markdown)).strip() + "\n"


class DevtoPublisher:
    def __init__(self, settings: dict, api_key: str | None = None, session: requests.Session | None = None,
                 sleep: Callable[[float], None] = time.sleep):
        self.cfg = settings["publishing"].get("devto", {})
        self.key = api_key if api_key is not None else os.environ.get("DEVTO_API_KEY", "")
        self.session = session or requests.Session()
        self.sleep = sleep
        self._checked: tuple[bool, str] | None = None

    def _request(self, method: str, url: str, **kw) -> requests.Response | None:
        headers = {"api-key": self.key, "Accept": "application/vnd.forem.api-v1+json",
                   "User-Agent": "denwix-content-automation/1.0"}
        for attempt in range(1, 4):
            try:
                resp = self.session.request(method, url, headers=headers, timeout=60, **kw)
            except requests.RequestException as exc:
                log.warning("dev.to %s failed: %s (attempt %d)", method, exc.__class__.__name__, attempt)
                self.sleep(10 * attempt)
                continue
            if resp.status_code == 429 or resp.status_code >= 500:
                ra = resp.headers.get("Retry-After", "") if hasattr(resp, "headers") else ""
                pause = min(int(ra) if str(ra).isdigit() else 30 * attempt, 120)
                log.warning("dev.to %s -> %d, waiting %ss", method, resp.status_code, pause)
                self.sleep(pause)
                continue
            return resp
        return None

    def available(self) -> tuple[bool, str]:
        if self._checked:
            return self._checked
        if not self.cfg.get("enabled", True):
            self._checked = (False, "dev.to publishing is disabled in config/settings.json")
        elif not self.key:
            self._checked = (False, "DEVTO_API_KEY secret is not configured")
        else:
            resp = self._request("GET", f"{API}/users/me")
            if resp is None:
                self._checked = (False, "dev.to API unreachable")
            elif resp.status_code == 200:
                self._checked = (True, "")
            elif resp.status_code == 401:
                self._checked = (False, "dev.to rejected DEVTO_API_KEY (HTTP 401)")
            else:
                self._checked = (False, f"dev.to /users/me returned HTTP {resp.status_code}")
        if not self._checked[0]:
            log.warning("dev.to publishing unavailable: %s", self._checked[1])
        return self._checked

    def publish(self, title: str, body: str, tags: list[str], description: str = "",
                canonical_url: str | None = None, image_dir_url: str = "", main_image: str = "") -> PublishResult:
        ok, reason = self.available()
        if not ok:
            return PublishResult(False, "unavailable", reason)
        article = {
            "title": title[:128],
            "body_markdown": prepare_body(body, image_dir_url),
            "published": bool(self.cfg.get("published", True)),
            "tags": devto_tags(tags, self.cfg.get("max_tags", 4)),
        }
        if description:
            article["description"] = description[:300]
        if main_image:
            article["main_image"] = main_image
        canonical = canonical_url or self.cfg.get("canonical_url") or ""
        if canonical:
            article["canonical_url"] = canonical
        resp = self._request("POST", f"{API}/articles", json={"article": article})
        if resp is None:
            return PublishResult(False, "failed", "dev.to API unreachable while creating the article")
        if resp.status_code == 201:
            data = resp.json() or {}
            if data.get("url"):
                state = "public" if data.get("published", article["published"]) else "draft"
                log.info("dev.to confirmed article %s (%s)", data.get("id"), state)
                return PublishResult(True, "published", "", data["url"], str(data.get("id")), {"publishStatus": state})
            return PublishResult(False, "failed", "dev.to returned 201 without an article URL")
        snippet = re.sub(r"\s+", " ", resp.text)[:300]
        return PublishResult(False, "failed", f"dev.to create-article returned HTTP {resp.status_code}: {snippet}")

    def my_titles(self) -> list[str]:
        """Titles of everything already on this dev.to account (published or not)."""
        if not self.key:
            return []
        resp = self._request("GET", f"{API}/articles/me/all", params={"per_page": 1000})
        if resp is None or resp.status_code != 200:
            return []
        return [a.get("title", "") for a in (resp.json() or []) if isinstance(a, dict)]

    def update_body(self, article_id: str, body: str, image_dir_url: str, main_image: str = "") -> PublishResult:
        """Replace the markdown of an existing article (used to add screenshots to older posts)."""
        ok, reason = self.available()
        if not ok:
            return PublishResult(False, "unavailable", reason)
        resp = self._request("PUT", f"{API}/articles/{article_id}",
                             json={"article": {"body_markdown": prepare_body(body, image_dir_url),
                                               **({"main_image": main_image} if main_image else {})}})
        if resp is not None and resp.status_code == 200 and (resp.json() or {}).get("url"):
            return PublishResult(True, "published", "", resp.json()["url"], str(article_id))
        code = getattr(resp, "status_code", "no response")
        return PublishResult(False, "failed", f"dev.to update returned {code}")

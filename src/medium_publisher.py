"""Medium publishing through Medium's documented REST API only.

Status (checked 2026): Medium's public API (https://github.com/Medium/medium-api-docs)
is archived and Medium no longer issues new integration tokens. Tokens that
already exist keep working. So this module:

* publishes only when a MEDIUM_INTEGRATION_TOKEN secret is present and the API
  accepts it (GET /v1/me returns 200);
* otherwise reports "unavailable" with the exact reason, and the caller keeps the
  Medium-ready markdown + screenshots in the repository;
* never uses browser automation, private endpoints, passwords or CAPTCHA tricks;
* only reports success when Medium returns 201 with a post URL.
"""
from __future__ import annotations

import logging
import mimetypes
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import requests

log = logging.getLogger("medium")

API = "https://api.medium.com/v1"
NO_TOKEN_REASON = (
    "MEDIUM_INTEGRATION_TOKEN secret is not configured. Medium's official API no longer issues new "
    "integration tokens, and browser-based publishing is not an authorized method, so the article was "
    "saved as Medium-ready markdown in the repository instead."
)
IMAGE_RE = re.compile(r"!\[([^\]]*)\]\((screenshots/[^)\s]+)\)")
SUPPORTED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/tiff"}


@dataclass
class PublishResult:
    success: bool
    status: str  # published | unavailable | failed
    reason: str = ""
    url: str | None = None
    post_id: str | None = None
    details: dict = field(default_factory=dict)


class MediumPublisher:
    def __init__(self, settings: dict, token: str | None = None, session: requests.Session | None = None,
                 sleep: Callable[[float], None] = time.sleep):
        self.cfg = settings["publishing"]["medium"]
        self.token = token if token is not None else os.environ.get("MEDIUM_INTEGRATION_TOKEN", "")
        self.session = session or requests.Session()
        self.sleep = sleep
        self.user_id: str | None = None
        self._checked: tuple[bool, str] | None = None

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token}", "Accept": "application/json", "Accept-Charset": "utf-8"}

    def _request(self, method: str, url: str, **kw) -> requests.Response | None:
        for attempt in range(1, 4):
            try:
                resp = self.session.request(method, url, headers=self._headers(), timeout=60, **kw)
            except requests.RequestException as exc:
                log.warning("Medium %s %s failed: %s (attempt %d)", method, url, exc.__class__.__name__, attempt)
                self.sleep(10 * attempt)
                continue
            if resp.status_code == 429 or resp.status_code >= 500:
                log.warning("Medium %s %s -> %d (attempt %d)", method, url, resp.status_code, attempt)
                self.sleep(20 * attempt)
                continue
            return resp
        return None

    def available(self) -> tuple[bool, str]:
        if self._checked:
            return self._checked
        if not self.cfg.get("enabled", True):
            self._checked = (False, "Medium publishing is disabled in config/settings.json")
        elif not self.token:
            self._checked = (False, NO_TOKEN_REASON)
        else:
            resp = self._request("GET", f"{API}/me")
            if resp is None:
                self._checked = (False, "Medium API unreachable (network error or repeated 5xx)")
            elif resp.status_code == 200:
                self.user_id = resp.json().get("data", {}).get("id")
                self._checked = (bool(self.user_id), "" if self.user_id else "Medium /me returned no user id")
            elif resp.status_code == 401:
                self._checked = (False, "Medium rejected MEDIUM_INTEGRATION_TOKEN (HTTP 401: invalid or revoked token)")
            elif resp.status_code == 403:
                self._checked = (False, "Medium refused API access for this token (HTTP 403)")
            else:
                self._checked = (False, f"Medium /me returned unexpected HTTP {resp.status_code}")
        if not self._checked[0]:
            log.warning("Medium publishing unavailable: %s", self._checked[1])
        return self._checked

    def upload_image(self, path: Path) -> str | None:
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if mime not in SUPPORTED_IMAGE_TYPES:
            log.warning("Medium does not accept %s images (%s); not uploaded", mime, path.name)
            return None
        with open(path, "rb") as fh:
            resp = self._request("POST", f"{API}/images", files={"image": (path.name, fh.read(), mime)})
        if resp is not None and resp.status_code in (200, 201):
            return resp.json().get("data", {}).get("url")
        log.warning("Image upload failed for %s: %s", path.name, getattr(resp, "status_code", "no response"))
        return None

    def publish(self, title: str, markdown: str, tags: list[str], article_dir: Path,
                canonical_url: str | None = None) -> PublishResult:
        ok, reason = self.available()
        if not ok:
            return PublishResult(False, "unavailable", reason)

        content = markdown
        if self.cfg.get("upload_images", True):
            def swap(m: re.Match) -> str:
                url = self.upload_image(article_dir / m.group(2))
                return f"![{m.group(1)}]({url})" if url else ""
            content = IMAGE_RE.sub(swap, content)
        else:
            content = IMAGE_RE.sub("", content)

        body = {
            "title": title[:100],
            "contentFormat": "markdown",
            "content": content,
            "tags": [t[:25] for t in tags][: self.cfg.get("max_tags", 5)],
            "publishStatus": self.cfg.get("publish_status", "public"),
            "license": self.cfg.get("license", "all-rights-reserved"),
            "notifyFollowers": bool(self.cfg.get("notify_followers", False)),
        }
        canonical = canonical_url or self.cfg.get("canonical_url") or ""
        if canonical:
            body["canonicalUrl"] = canonical
        resp = self._request("POST", f"{API}/users/{self.user_id}/posts", json=body)
        if resp is None:
            return PublishResult(False, "failed", "Medium API unreachable while creating the post")
        if resp.status_code == 201:
            data = resp.json().get("data", {})
            if data.get("url"):
                log.info("Medium confirmed post %s (%s)", data.get("id"), data.get("publishStatus"))
                return PublishResult(True, "published", "", data["url"], data.get("id"), {"publishStatus": data.get("publishStatus")})
            return PublishResult(False, "failed", "Medium returned 201 without a post URL")
        snippet = re.sub(r"\s+", " ", resp.text)[:300]
        return PublishResult(False, "failed", f"Medium create-post returned HTTP {resp.status_code}: {snippet}")

"""Real screenshots of Denwix tool pages with Playwright (Chromium), optimised with Pillow.

The capture never types into or submits a tool: it only loads the public page
and photographs what any visitor sees.
"""
from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from PIL import Image

log = logging.getLogger("screenshots")

ALT_TEMPLATES = {
    "tool-interface": "{name} on Denwix: the tool interface as it appears when the page opens",
    "tool-panel": "{name} on Denwix: close-up of the main working area and its options",
    "full-page": "{name} on Denwix: full page view including the tool and its guide",
}


def alt_text(tool_name: str, kind: str) -> str:
    text = ALT_TEMPLATES.get(kind, "{name} on Denwix").format(name=tool_name.strip())
    if len(text) > 125:
        text = text[:122].rsplit(" ", 1)[0] + "..."
    return text


def optimize_image(src: Path, dest: Path, fmt: str = "png", quality: int = 85, max_width: int = 1600) -> Path:
    fmt = fmt.lower().replace("jpg", "jpeg")
    with Image.open(src) as img:
        img.load()
        if img.width > max_width:
            ratio = max_width / img.width
            img = img.resize((max_width, max(1, int(img.height * ratio))), Image.LANCZOS)
        if fmt == "jpeg":
            img = img.convert("RGB")
            img.save(dest, "JPEG", quality=quality, optimize=True, progressive=True)
        elif fmt == "webp":
            img.save(dest, "WEBP", quality=quality, method=6)
        else:
            img = img.convert("RGB")
            img.save(dest, "PNG", optimize=True)
    return dest


class ScreenshotError(RuntimeError):
    pass


class ScreenshotCapture:
    """Use as a context manager so one browser serves the whole run."""

    def __init__(self, settings: dict):
        self.settings = settings
        self.cfg = settings["screenshots"]
        self.user_agent = settings["site"]["user_agent"]
        self._pw = None
        self._browser = None

    def __enter__(self) -> "ScreenshotCapture":
        from playwright.sync_api import sync_playwright

        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        return self

    def __exit__(self, *exc) -> None:
        try:
            if self._browser:
                self._browser.close()
        finally:
            if self._pw:
                self._pw.stop()

    def capture(self, url: str, tool_name: str, out_dir: Path, base_name_prefix: str = "") -> list[dict]:
        if self._browser is None:
            raise ScreenshotError("ScreenshotCapture must be used inside a 'with' block")
        from playwright.sync_api import TimeoutError as PWTimeout

        cfg = self.cfg
        fmt = cfg.get("format", "png").lower()
        ext = "jpg" if fmt in ("jpg", "jpeg") else fmt
        shots_dir = out_dir / "screenshots"
        shots_dir.mkdir(parents=True, exist_ok=True)
        context = self._browser.new_context(
            viewport={"width": cfg.get("width", 1366), "height": cfg.get("height", 900)},
            device_scale_factor=cfg.get("device_scale_factor", 1),
            user_agent=self.user_agent,
            locale="en-US",
        )
        results: list[dict] = []
        try:
            page = context.new_page()
            timeout = cfg.get("navigation_timeout_ms", 45000)
            try:
                resp = page.goto(url, wait_until="networkidle", timeout=timeout)
            except PWTimeout:
                log.warning("networkidle timed out for %s; using 'load' state", url)
                resp = page.goto(url, wait_until="load", timeout=timeout)
            if resp is not None and resp.status >= 400:
                raise ScreenshotError(f"{url} returned HTTP {resp.status}")
            page.evaluate("document.fonts && document.fonts.ready")
            # Scroll once to trigger lazy images, then return to the top.
            page.evaluate(
                "async () => { for (let y = 0; y < document.body.scrollHeight; y += 700) "
                "{ window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } window.scrollTo(0, 0); }"
            )
            page.wait_for_timeout(1200)

            with tempfile.TemporaryDirectory() as tmp:
                raw = Path(tmp)

                def save(kind: str, shoot) -> None:
                    tmp_file = raw / f"{kind}.png"
                    shoot(tmp_file)
                    dest = shots_dir / f"{base_name_prefix}{kind}.{ext}"
                    optimize_image(tmp_file, dest, fmt, cfg.get("quality", 85), cfg.get("max_width", 1600))
                    results.append({"kind": kind, "path": dest, "alt": alt_text(tool_name, kind)})
                    log.info("Saved %s (%d KB)", dest.name, dest.stat().st_size // 1024)

                save("tool-interface", lambda p: page.screenshot(path=str(p), full_page=False))

                for selector in cfg.get("panel_selectors", []):
                    loc = page.locator(selector).first
                    try:
                        if loc.count() == 0 or not loc.is_visible():
                            continue
                        box = loc.bounding_box()
                    except Exception:  # noqa: BLE001 - invalid selector on this page
                        continue
                    if box and box["width"] >= 300 and 150 <= box["height"] <= 4000:
                        loc.scroll_into_view_if_needed()
                        save("tool-panel", lambda p, l=loc: l.screenshot(path=str(p)))
                        break

                if cfg.get("full_page", True):
                    height = page.evaluate("document.documentElement.scrollHeight")
                    max_h = cfg.get("max_full_page_height", 6000)
                    if height <= max_h:
                        save("full-page", lambda p: page.screenshot(path=str(p), full_page=True))
                    else:
                        clip = {"x": 0, "y": 0, "width": cfg.get("width", 1366), "height": max_h}
                        save("full-page", lambda p: page.screenshot(path=str(p), full_page=True, clip=clip))
        finally:
            context.close()
        return results

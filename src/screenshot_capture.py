"""Real screenshots of site tool pages with Playwright (Chromium), optimised with Pillow.

The capture never types into or submits a tool: it only loads the public page
and photographs what any visitor sees.
"""
from __future__ import annotations

import logging
import re
import tempfile
from pathlib import Path

from PIL import Image, ImageStat
from .common import SITE_NAME

log = logging.getLogger("screenshots")

ALT_TEMPLATES = {
    "tool-interface": "{name} on {site}: the tool interface as it appears when the page opens",
    "tool-panel": "{name} on {site}: close-up of the main working area and its options",
    "full-page": "{name} on {site}: full page view including the tool and its guide",
    "page-guide": "{name} on {site}: the guide and explanation section of the page",
}


def alt_text(tool_name: str, kind: str, highlights: list[str] | None = None) -> str:
    text = ALT_TEMPLATES.get(kind, "{name} on {site}").format(name=tool_name.strip(), site=SITE_NAME)
    if highlights:
        part = {"tool-interface": "tool interface", "tool-panel": "working area", "page-guide": "guide section"}.get(kind, "page")
        text = f"{tool_name.strip()} {part} on {SITE_NAME} with " + " and ".join(highlights) + " highlighted"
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


def looks_blank(path: Path) -> bool:
    """True for near-empty captures (a white box, a spinner, a tiny strip)."""
    with Image.open(path) as img:
        if img.width < 300 or img.height < 150:
            return True
        stat = ImageStat.Stat(img.convert("L"))
        return stat.stddev[0] < 12


HIGHLIGHT_JS = """
([el, label, dim]) => {
  const r = el.getBoundingClientRect();
  if (r.width < 4 || r.height < 4) return false;
  const sx = window.scrollX, sy = window.scrollY, pad = 6;
  const box = document.createElement('div');
  box.className = 'dwx-hl dwx-box';
  Object.assign(box.style, {position: 'absolute', left: (r.left + sx - pad) + 'px', top: (r.top + sy - pad) + 'px',
    width: (r.width + 2 * pad) + 'px', height: (r.height + 2 * pad) + 'px', border: '4px solid #f59e0b',
    borderRadius: '10px', zIndex: 2147483646, pointerEvents: 'none', boxSizing: 'border-box',
    boxShadow: dim ? '0 0 0 9999px rgba(15, 23, 42, 0.22)' : '0 0 0 3px rgba(245, 158, 11, 0.35)'});
  document.body.append(box);
  const tag = document.createElement('div');
  tag.className = 'dwx-hl dwx-tag';
  tag.textContent = label;
  Object.assign(tag.style, {position: 'absolute', left: '0px', top: '0px', background: '#f59e0b', color: '#111827',
    font: '600 16px/1.2 system-ui, -apple-system, Segoe UI, sans-serif', padding: '6px 12px', borderRadius: '8px',
    zIndex: 2147483647, pointerEvents: 'none', whiteSpace: 'nowrap', boxShadow: '0 2px 6px rgba(0,0,0,.25)'});
  document.body.append(tag);
  const tw = tag.offsetWidth, th = tag.offsetHeight;
  const others = [...document.querySelectorAll('.dwx-tag')].filter(t => t !== tag).map(t => t.getBoundingClientRect());
  const left = r.left - pad, right = r.right + pad - tw;
  // Candidate spots (viewport coords): above-left, above-right, below-left, inside-top-left.
  const above = r.top - pad - th - 6;
  // The tool box label goes top-left; a target's label goes top-right so it never hides the field's own label.
  const spots = dim ? [[left, above], [right, above], [left, r.bottom + pad + 6], [left + 12, r.top + 8]]
                    : [[right, above], [left, above], [right, r.bottom + pad + 6], [left + 12, r.top + 8]];
  const clash = (x, y) => others.some(o => x < o.right + 6 && x + tw > o.left - 6 && y < o.bottom + 6 && y + th > o.top - 6);
  let spot = spots.find(([x, y]) => y >= 4 && y + th <= window.innerHeight - 4 && !clash(x, y)) || spots[3];
  tag.style.left = Math.max(4, Math.min(spot[0], window.innerWidth - tw - 4)) + sx + 'px';
  tag.style.top = spot[1] + sy + 'px';
  return true;
}
"""

ACTION_WORDS = ("convert|generate|encode|decode|upload|check|analy[sz]e|create|calculate|start|run|compress|"
                "resize|format|minify|beautify|test|scan|extract|merge|split|translate|validate|build|shorten|"
                "hash|crop|optimi[sz]e|get |make|submit|search|lookup|look up|measure|compare")
NOT_ACTION = "clear|reset|remove|delete|cancel|close|swap|sample|example|copy|download|fit|zoom|100%|share|more|less|show|hide"

PANEL_JS = """
([words, notWords, maxH]) => {
  const good = new RegExp(words, 'i'), bad = new RegExp('^(' + notWords + ')\\\\b|\\\\b(' + notWords + ')$', 'i');
  const skip = el => el.closest('header, nav, footer, aside, details, [class*=cookie], [id*=cookie], [class*=consent]');
  const main = document.querySelector('main') || document.body;
  const shown = el => { const b = el.getBoundingClientRect(); const cs = getComputedStyle(el);
                        return b.width > 0 && b.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const text = el => (el.innerText || el.value || '').replace(/\\s+/g, ' ').trim();
  const inputs = 'input[type=file], textarea, select, input[type=text], input[type=url], input[type=number], ' +
                 'input[type=email], input:not([type]), [contenteditable=true]';
  const cardLike = n => { const cs = getComputedStyle(n);
    return (parseFloat(cs.borderTopWidth) > 0 || cs.boxShadow !== 'none') && parseFloat(cs.borderTopLeftRadius) >= 4; };
  const pickPanel = (start, minH) => {
    let node = start.parentElement, best = null, bestCard = null;
    while (node && node !== main && node !== document.body) {
      const b = node.getBoundingClientRect();
      if (b.height > maxH || node.querySelector('h1') || node.querySelectorAll('h2').length > 1) break;
      if (b.width >= 400 && b.height >= minH && node.querySelector(inputs)) {
        best = node;
        if (cardLike(node)) bestCard = node;
      }
      node = node.parentElement;
    }
    return bestCard || best;
  };
  // 1) The button that runs the tool (Convert, Generate, Upload...).
  const buttons = [...main.querySelectorAll('button, input[type=submit], input[type=button], [role=button]')]
    .filter(el => !skip(el) && shown(el) && text(el).length >= 2 && text(el).length <= 30);
  for (const action of buttons.filter(el => good.test(text(el)) && !bad.test(text(el)))) {
    const panel = pickPanel(action, 60);
    if (panel) return {panel, target: action, kind: 'button', label: text(action)};
  }
  // 2) No run button (the tool works live): mark where the user starts, the upload area or the input box.
  for (const el of main.querySelectorAll(inputs)) {
    if (skip(el)) continue;
    let target = el, kind = 'input';
    if (el.matches('input[type=file]')) {
      kind = 'upload';
      target = el.closest('label') && shown(el.closest('label')) ? el.closest('label') : null;
      let n = el.parentElement;
      while (!target && n && n !== main) {
        const b = n.getBoundingClientRect();
        if (shown(n) && b.width >= 200 && b.height >= 60) target = n;
        n = n.parentElement;
      }
      if (!target) continue;
    } else if (!shown(el) || el.matches('select')) {
      continue;
    }
    const panel = pickPanel(target, 180);
    if (panel) return {panel, target, kind, label: ''};
  }
  return null;
}
"""

HIDE_OVERLAYS_JS = """
() => {
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.position !== 'fixed' && cs.position !== 'sticky') continue;
    const r = el.getBoundingClientRect();
    const tag = ((el.id || '') + ' ' + (el.getAttribute('class') || '') + ' ' + (el.innerText || '').slice(0, 300));
    const banner = /cookie|consent|gdpr/i.test(tag);
    const floatingButton = r.width < 120 && r.height < 120 && r.top > window.innerHeight - 200;
    if (banner || floatingButton) el.style.setProperty('display', 'none', 'important');
  }
}
"""


def hide_overlays(page) -> None:
    """Hide cookie banners and floating buttons so they never cover the tool (nothing is clicked)."""
    try:
        page.evaluate(HIDE_OVERLAYS_JS)
    except Exception:  # noqa: BLE001
        pass


TARGET_TAGS = {"upload": ("Drop or choose your file here", "the upload area"),
               "input": ("Enter your input here", "the input box")}


def find_panel(page, max_height: int = 1000):
    """Locate the tool and the one thing a user acts on first.

    Returns (panel, target, tag_text, note) or (None, None, "", ""). The panel is the card around the
    tool. The target is the button that runs the tool; for live tools without one it is the upload area
    or the input box. Labels, Copy/Clear/Download style buttons and plain text are never chosen."""
    try:
        handle = page.evaluate_handle(PANEL_JS, [ACTION_WORDS, NOT_ACTION, max_height])
        info = handle.json_value() if handle else None
        if not info:
            return None, None, "", ""
        panel = handle.get_property("panel").as_element()
        target = handle.get_property("target").as_element()
        kind = info.get("kind")
        log.info("Tool area: %s target (%s)", kind, info.get("label") or "-")
        if kind == "button":
            label = button_label(target)
            if not label:
                return panel, None, "", ""
            return panel, target, f"Click: {label}", f"the {label} button"
        tag, note = TARGET_TAGS.get(kind, ("", ""))
        return panel, target, tag, note
    except Exception:  # noqa: BLE001
        return None, None, "", ""


def button_label(button) -> str:
    try:
        text = button.inner_text() or button.get_attribute("value") or ""
    except Exception:  # noqa: BLE001
        return ""
    text = re.sub(r"\s+", " ", text).strip()
    return text if 2 <= len(text) <= 30 else ""


def in_view(loc, viewport_height: int) -> bool:
    """Element fully inside the current viewport, so the box drawn around it is in the shot."""
    try:
        box = loc.bounding_box()
    except Exception:  # noqa: BLE001
        return False
    return bool(box) and box["y"] >= 50 and box["y"] + box["height"] + 14 <= viewport_height and box["width"] > 0


def highlight(page, loc, label: str, dim: bool = False) -> bool:
    try:
        return bool(loc.evaluate("(el, args) => (" + HIGHLIGHT_JS + ")([el, args[0], args[1]])", [label, dim]))
    except Exception as exc:  # noqa: BLE001
        log.info("Highlight skipped: %s", exc.__class__.__name__)
        return False


def clear_highlights(page) -> None:
    try:
        page.evaluate("document.querySelectorAll('.dwx-hl').forEach(e => e.remove())")
    except Exception:  # noqa: BLE001
        pass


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
            hide_overlays(page)

            with tempfile.TemporaryDirectory() as tmp:
                raw = Path(tmp)

                def save(kind: str, shoot, notes: list[str] | None = None) -> bool:
                    tmp_file = raw / f"{kind}.png"
                    shoot(tmp_file)
                    if kind in ("tool-panel", "page-guide") and looks_blank(tmp_file):
                        log.info("Skipped %s: capture looks blank", kind)
                        return False
                    dest = shots_dir / f"{base_name_prefix}{kind}.{ext}"
                    optimize_image(tmp_file, dest, fmt, cfg.get("quality", 85), cfg.get("max_width", 1600))
                    results.append({"kind": kind, "path": dest, "alt": alt_text(tool_name, kind, notes),
                                    "highlights": notes or []})
                    log.info("Saved %s (%d KB)", dest.name, dest.stat().st_size // 1024)
                    return True

                vh = cfg.get("height", 900)
                panel, target, tag, note = find_panel(page, vh)

                # 1) Interface: the real tool on screen, outlined only when it fits fully in the shot.
                page.evaluate("window.scrollTo(0, 0)")
                if panel is not None:
                    box = panel.bounding_box()
                    if box and box["y"] + box["height"] + 14 > vh:
                        top = max(0, box["y"] - max(80, (vh - box["height"]) // 2))
                        page.evaluate(f"window.scrollTo(0, {int(top)})")
                page.wait_for_timeout(400)
                hide_overlays(page)
                notes = []
                if panel is not None and in_view(panel, vh) and highlight(page, panel, "Main tool area", dim=True):
                    notes.append("main tool area")
                    if target is not None and in_view(target, vh) and highlight(page, target, tag):
                        notes.append(note)
                save("tool-interface", lambda p: page.screenshot(path=str(p), full_page=False), notes)
                clear_highlights(page)

                # 2) Close-up of the tool panel (with a margin so the marks stay in frame).
                if panel is not None:
                    panel.scroll_into_view_if_needed()
                    page.evaluate("window.scrollBy(0, -60)")
                    page.wait_for_timeout(300)
                    notes = []
                    if target is not None and highlight(page, target, tag):
                        notes.append(note)
                    box = panel.bounding_box()
                    if box:
                        sy = page.evaluate("window.scrollY")
                        width = page.evaluate("document.documentElement.clientWidth")
                        x = max(0, box["x"] - 20)
                        clip = {"x": x, "y": max(0, box["y"] + sy - 56),
                                "width": min(width - x, box["width"] + 40), "height": box["height"] + 80}
                        save("tool-panel", lambda p, c=clip: page.screenshot(path=str(p), full_page=True, clip=c), notes)
                    clear_highlights(page)

                # 3) A later content section (guide / how-to), its heading marked.
                heads = page.locator("main h2")
                try:
                    count = heads.count()
                except Exception:  # noqa: BLE001
                    count = 0
                for idx in range(1, min(count, 4)):
                    head = heads.nth(idx)
                    try:
                        if not head.is_visible():
                            continue
                        head.scroll_into_view_if_needed()
                        page.evaluate("window.scrollBy(0, -80)")
                        page.wait_for_timeout(400)
                        text = re.sub(r"\s+", " ", head.inner_text()).strip()
                    except Exception:  # noqa: BLE001
                        continue
                    if not text or not in_view(head, vh):
                        continue
                    short = text if len(text) <= 60 else text[:57].rsplit(" ", 1)[0] + "..."
                    marked = highlight(page, head, "Guide section")
                    ok = save("page-guide", lambda p: page.screenshot(path=str(p), full_page=False),
                              [f'the "{short}" heading'] if marked else [])
                    clear_highlights(page)
                    if ok:
                        break
                page.evaluate("window.scrollTo(0, 0)")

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

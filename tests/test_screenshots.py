from pathlib import Path

import pytest
from PIL import Image

from src.screenshot_capture import ScreenshotCapture, alt_text, looks_blank, optimize_image


def test_alt_text_length():
    assert len(alt_text("A" * 200, "tool-interface")) <= 125
    assert "Image Converter" in alt_text("Image Converter", "tool-panel")


@pytest.mark.parametrize("fmt,ext", [("png", "png"), ("jpeg", "jpg"), ("webp", "webp")])
def test_optimize_image_resizes(tmp_path, fmt, ext):
    src = tmp_path / "raw.png"
    Image.new("RGBA", (3000, 1500), (40, 90, 200, 255)).save(src)
    out = optimize_image(src, tmp_path / f"out.{ext}", fmt, 80, 1600)
    with Image.open(out) as img:
        assert img.width == 1600 and img.height == 800


PAGE = """<!doctype html><html><body style="margin:0;font:18px sans-serif"><main>
<h1 style="background:#1e3a8a;color:#fff;padding:30px">Test Tool</h1>
<form style="width:700px;height:320px;background:linear-gradient(90deg,#f97316,#16a34a);padding:20px">
<textarea style="width:600px;height:150px">sample text</textarea><button>Go</button></form>
<h2>How it works</h2><p>Some explanation.</p>
<h2 style="background:#7c3aed;color:#fff;padding:20px">Tips and guide</h2>
<div style="height:900px;background:repeating-linear-gradient(45deg,#000 0 10px,#fde047 10px 20px)">long content</div>
</main></body></html>"""


def _browser_available() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _browser_available(), reason="Playwright Chromium not installed")
def test_real_capture_of_local_page(settings, tmp_path):
    html = tmp_path / "page.html"
    html.write_text(PAGE, encoding="utf-8")
    with ScreenshotCapture(settings) as cap:
        shots = cap.capture(html.as_uri(), "Test Tool", tmp_path / "article")
    kinds = {s["kind"] for s in shots}
    assert {"tool-interface", "tool-panel", "page-guide", "full-page"} <= kinds
    for s in shots:
        assert Path(s["path"]).stat().st_size > 0
        with Image.open(s["path"]) as img:
            assert img.width >= 300 and img.height >= 150
        assert s["alt"]


def test_blank_detection(tmp_path):
    blank = tmp_path / "b.png"
    Image.new("RGB", (800, 400), (255, 255, 255)).save(blank)
    busy = tmp_path / "c.png"
    img = Image.new("RGB", (800, 400), (255, 255, 255))
    for x in range(0, 800, 20):
        for y in range(400):
            img.putpixel((x, y), (0, 0, 0))
    img.save(busy)
    assert looks_blank(blank) and not looks_blank(busy)

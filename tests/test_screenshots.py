from pathlib import Path

import pytest
from PIL import Image

from src.screenshot_capture import ScreenshotCapture, alt_text, optimize_image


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


PAGE = """<!doctype html><html><body><main><h1>Test Tool</h1>
<form style="width:600px;height:300px;border:1px solid #000"><textarea></textarea><button>Go</button></form>
<div style="height:2500px">long content</div></main></body></html>"""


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
    assert {"tool-interface", "tool-panel", "full-page"} <= kinds
    for s in shots:
        assert Path(s["path"]).stat().st_size > 0
        with Image.open(s["path"]) as img:
            assert img.width >= 300 and img.height >= 150
        assert s["alt"]

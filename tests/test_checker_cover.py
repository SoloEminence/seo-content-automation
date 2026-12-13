from pathlib import Path

from PIL import Image

from src.article_builder import insert_screenshots
from src.cover_image import make_cover
from src.prepublish_checker import check_article

B = "https://denwix.com/"
DISC = "AI note."


def body(extra=""):
    secs = ["Start", "Options", "Steps", "Tips", "Frequently Asked Questions", "Conclusion"]
    parts = ["Intro with a [tool](https://denwix.com/image-converter/)."]
    for s in secs:
        parts.append(f"## {s}\n\n" + " ".join(["word"] * 230))
    parts.append("| A | B |\n|---|---|\n| 1 | 2 |")
    return "\n\n".join(parts) + extra + f"\n\n---\n\n*{DISC}*\n"


def run(settings, text, tmp_path, **kw):
    args = dict(settings=settings, title="A clear and useful article title", description="d", tags=["webp"],
                body=text, article_dir=tmp_path, host="denwix.com", link_ok=lambda u: True,
                image_ok=lambda u: True, own_titles=[], disclosure=DISC)
    args.update(kw)
    return check_article(**args)


def test_good_article_passes(settings, tmp_path):
    r = run(settings, body(), tmp_path)
    assert r.ok, r.errors


def test_blocks_problems(settings, tmp_path):
    bad = body("\n\nSee [x](https://evil.example/) and [[SCREENSHOT_GUIDE]] ![](screenshots/missing.png)")
    r = run(settings, bad, tmp_path, link_ok=lambda u: False,
            own_titles=["A clear and useful article title"])
    text = " ".join(r.errors)
    for needle in ("non-Denwix link", "dead link", "placeholder", "missing", "bad alt", "near-identical"):
        assert needle in text, needle
    assert not r.ok


def test_unreachable_hosted_image_blocks(settings, tmp_path):
    r = run(settings, body("\n\n![alt](https://raw.example/x.png)"), tmp_path, image_ok=lambda u: False)
    assert any("not reachable" in e for e in r.errors)


def test_missing_disclosure_blocks(settings, tmp_path):
    r = run(settings, body().replace(DISC, ""), tmp_path)
    assert any("disclosure" in e for e in r.errors)


def test_cover_image(tmp_path):
    shot = tmp_path / "s.png"
    Image.new("RGB", (1366, 900), (200, 50, 50)).save(shot)
    out = make_cover("How to Convert JPG to WebP in Your Browser: A Beginner Tutorial With Many Words",
                     "JPG to WebP Converter", shot, tmp_path / "cover.png")
    with Image.open(out) as img:
        assert img.size == (1000, 420)


def test_screenshots_spread_one_per_section(tmp_path):
    md = "Intro.\n\n" + "\n\n".join(f"## S{i}\n\nPara {i}.\n\nMore {i}." for i in range(6))
    shots = [{"kind": k, "path": tmp_path / "screenshots" / f"{k}.png", "alt": k, "highlights": ["x"]}
             for k in ("tool-interface", "tool-panel", "page-guide")]
    out = insert_screenshots(md, shots, "Tool", tmp_path)
    sections = out.split("\n## ")
    assert [sum("![" in s for s in sections)].count(0) == 0
    assert max(s.count("![") for s in sections) == 1
    assert "Figure 1:" in out and "Figure 3:" in out and "(highlighted: x)" in out


def test_adjacent_markers_collapse(tmp_path):
    md = "Intro.\n\n## A\n\nText.\n\n[[SCREENSHOT_INTERFACE]]\n\n[[SCREENSHOT_DETAIL]]\n\n## B\n\nMore."
    shots = [{"kind": k, "path": tmp_path / "screenshots" / f"{k}.png", "alt": k} for k in ("tool-interface", "tool-panel")]
    out = insert_screenshots(md, shots, "Tool", tmp_path)
    assert out.count("![") == 1


def test_blocks_copied_text(settings, tmp_path):
    earlier = body()
    r = run(settings, body(), tmp_path, previous={"old-post": earlier})
    assert any("repeats the earlier article" in e for e in r.errors)
    page = "This free tool turns any picture into a small file that loads quickly on every page of your site today"
    r = run(settings, body("\n\n" + page + "."), tmp_path, source_text=page)
    assert any("copied from the Denwix page" in e for e in r.errors)


def test_original_text_passes(settings, tmp_path):
    other = "## Other\n\n" + " ".join(f"different{i} wording{i}" for i in range(400))
    r = run(settings, body(), tmp_path, previous={"other": other}, source_text="Some page facts about the tool.")
    assert r.ok, r.errors


def test_cover_title_never_reaches_screenshot(tmp_path):
    from PIL import ImageDraw

    from src import cover_image as ci
    shot = tmp_path / "s.png"
    Image.new("RGB", (1366, 900), (255, 255, 255)).save(shot)
    out = make_cover("Fixing Broken Backlink Code: A Troubleshooting Guide for Link Formats", "Free Backlink Generator",
                     shot, tmp_path / "c.png")
    with Image.open(out) as img:
        # The white screenshot card starts at x=586; the gap before it holds no white title pixels.
        gap = img.crop((550, 100, 584, 330)).convert("L")
        assert max(gap.getdata()) < 200


def test_blocks_long_passage_from_own_article(settings, tmp_path):
    passage = "this exact sentence about converting files was already written word for word in another one of our posts"
    other = "## Old\n\n" + " ".join(f"older{i}" for i in range(300)) + " " + passage
    r = run(settings, body("\n\n" + passage + "."), tmp_path, previous={"old": other})
    assert any("words in a row repeat" in e for e in r.errors)

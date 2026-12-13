from pathlib import Path

from src import article_builder as ab
from src.common import SecretRedactor, slugify, word_count


def shots(d: Path):
    return [{"kind": "tool-interface", "path": d / "screenshots" / "tool-interface.png", "alt": "Image Converter interface"},
            {"kind": "tool-panel", "path": d / "screenshots" / "tool-panel.png", "alt": "Main working area"}]


def test_markers_replaced_in_place(tmp_path):
    md = "Intro.\n\n## Start\n\nOpen the page.\n\n[[SCREENSHOT_INTERFACE]]\n\n## Options\n\nPick.\n\n[[SCREENSHOT_DETAIL]]\n"
    out = ab.insert_screenshots(md, shots(tmp_path), "Image Converter", tmp_path)
    assert out.index("tool-interface.png") < out.index("## Options") < out.index("tool-panel.png")
    assert "[[SCREENSHOT" not in out
    assert "![Image Converter interface](screenshots/tool-interface.png)" in out


def test_no_marker_places_after_first_section_paragraph(tmp_path):
    md = "Intro.\n\n## Start\n\nFirst paragraph.\n\nSecond paragraph.\n"
    out = ab.insert_screenshots(md, shots(tmp_path)[:1], "Image Converter", tmp_path)
    assert out.index("First paragraph.") < out.index("tool-interface.png") < out.index("Second paragraph.")


def test_markers_removed_without_screenshots(tmp_path):
    out = ab.insert_screenshots("A\n\n[[SCREENSHOT_INTERFACE]]\n\nB", [], "X", tmp_path)
    assert "SCREENSHOT" not in out


def test_build_files_and_format_check(tmp_path):
    art = {"title": "My Title", "subtitle": "Sub"}
    md = ab.build_article_md(art, "Body text", {"title": "My Title", "tags": ["a", "b"], "x": None})
    assert md.startswith("---\n") and "# My Title" in md and 'tags: ["a", "b"]' in md
    assert ab.check_article_format(md) == []
    medium = ab.build_medium_md(art, "Body", "AI disclosure")
    assert medium.startswith("# My Title") and "*AI disclosure*" in medium
    bad = "# A\n\n# B\n\n![](x.png)\n\n```code"
    problems = ab.check_article_format(bad)
    assert len(problems) == 3


def test_helpers(monkeypatch):
    assert slugify("PNG → JPG: A Guide!") == "png-jpg-a-guide"
    assert word_count("## Head\n\nTwo words [link text](http://x) ![alt](y.png)") == 5
    monkeypatch.setenv("GEMINI_API_KEY", "SECRET-VALUE-123")
    r = SecretRedactor()
    assert "SECRET" not in r.redact("calling with SECRET-VALUE-123 and ?key=abc&x=1 Bearer tok.123")
    assert "abc" not in r.redact("?key=abc&x=1")

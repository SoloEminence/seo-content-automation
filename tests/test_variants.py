import json

from src import main as m
from src.medium_publisher import PublishResult


class Writer:
    last_model = "fake"

    def __init__(self):
        self.calls = 0

    def generate(self, tool, angle, related, previous):
        self.calls += 1
        n = self.calls
        words = " ".join(f"unique{n}word{i}" for i in range(260))
        md = (f"Intro {n} with the [tool](https://denwix.com/tool/).\n\n" +
              "\n\n".join(f"## Part {n}-{k}\n\n{words}" for k in range(5)) +
              "\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n## Frequently Asked Questions\n\nQ.\n\n## Conclusion\n\nEnd.")
        return {"title": f"Fresh guide number {n} to the tool", "subtitle": "Sub", "meta_description": "Desc",
                "tags": ["tool"], "markdown": md, "quality_warnings": []}


class Links:
    class verifier:
        @staticmethod
        def verify(url):
            return True

    def related_tools(self, tool):
        return []

    def process(self, md, tool):
        return md, {}


class Detector:
    def previous_titles(self):
        return []

    def duplicate_title(self, t):
        return None

    def duplicate_content(self, md):
        return None


class Platform:
    name, full_article = "telegraph", True

    def __init__(self):
        self.posts = []

    def publish(self, post):
        self.posts.append(post)
        return PublishResult(True, "published", url=f"https://telegra.ph/p{len(self.posts)}", post_id="x")


def test_each_platform_gets_its_own_new_article(settings, tmp_path, monkeypatch):
    arts = tmp_path / "articles"
    src = arts / "tool" / "2026-12-13-original"
    (src / "screenshots").mkdir(parents=True)
    (src / "article.md").write_text("---\nt: x\n---\n# T\n\n*S*\n\nOriginal text here.\n", encoding="utf-8")
    (src / "meta.json").write_text(json.dumps({"title": "Original", "tool": "Tool", "tool_url": "https://denwix.com/tool/",
                                               "screenshots": []}), encoding="utf-8")
    monkeypatch.setattr(m, "ARTICLES_DIR", arts)
    monkeypatch.setattr(m, "ROOT", arts.parent)
    monkeypatch.setattr(m, "TOOLS_PATH", tmp_path / "tools.json")
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    plat = Platform()
    monkeypatch.setattr("src.syndication.enabled_platforms", lambda settings: [plat])
    entry = {"id": "orig", "status": "published", "path": "articles/tool/2026-12-13-original", "angle": "a",
             "tool_url": "https://denwix.com/tool/", "created_at": m.utc_now_iso(), "published_at": m.utc_now_iso(),
             "destinations": {"devto": {"url": "https://dev.to/x", "images": False}}}
    history = {"articles": [entry]}
    tools_db = {"tools": {"https://denwix.com/tool/": {"name": "Tool", "url": "https://denwix.com/tool/", "summary": "s"}}}
    writer = Writer()
    m.cross_post_recent(settings, history, tools_db, Links(), Detector(), lambda: writer)
    assert writer.calls == 1 and len(plat.posts) == 1
    sent = plat.posts[0]
    assert sent["title"] == "Fresh guide number 1 to the tool" and "Original text here" not in sent["markdown"]
    assert "Originally published" not in sent["markdown"]
    variant = history["articles"][-1]
    assert variant["variant_of"] == "orig" and variant["status"] == "published"
    assert entry["syndication"]["telegraph"]["url"] == "https://telegra.ph/p1"
    # next run: already done, nothing new is written
    m.cross_post_recent(settings, history, tools_db, Links(), Detector(), lambda: writer)
    assert writer.calls == 1

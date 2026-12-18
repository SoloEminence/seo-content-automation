import json

from src import reddit_finder as rf

TOOL = {"name": "WebP to JPG", "url": "https://denwix.com/webp-to-jpg/", "kind": "tool", "summary": "Converts WebP images. " * 10}


def answer(threads):
    return "Here you go:\n```json\n" + json.dumps({"threads": threads}) + "\n```"


def test_parse_keeps_only_reddit_threads():
    text = answer([
        {"url": "https://old.reddit.com/r/webdev/comments/AbC123/cant_open_webp/?utm=x", "title": "t", "problem": "p", "reply": "r"},
        {"url": "https://example.com/r/webdev/comments/abc/", "reply": "r"},  # not reddit
        {"url": "https://www.reddit.com/r/webdev/", "reply": "r"},  # not a thread
        {"url": "https://www.reddit.com/r/webdev/comments/zz9/x/", "reply": ""},  # no draft
    ])
    got = rf.parse_threads(text)
    assert [t["url"] for t in got] == ["https://www.reddit.com/r/webdev/comments/abc123/"]
    assert got[0]["subreddit"] == "webdev"
    assert rf.parse_threads("not json") == []


class Writer:
    def __init__(self, text):
        self.text, self.calls = text, 0

    def _call(self, prompt, config=None):
        self.calls += 1
        assert TOOL["url"] in prompt
        return self.text


def test_find_threads_queues_once_and_writes_digest(tmp_path, monkeypatch, settings):
    monkeypatch.setattr(rf, "QUEUE_PATH", tmp_path / "q.json")
    monkeypatch.setattr(rf, "DIGEST_PATH", tmp_path / "digest.md")
    reply = f"Re-save it as JPG in any editor. Or use {TOOL['url']} (disclosure: I run Denwix)"
    w = Writer(answer([{"url": "https://www.reddit.com/r/help/comments/k1/x/", "title": "WebP help", "problem": "p", "reply": reply},
                       {"url": "https://www.reddit.com/r/help/comments/k2/y/", "title": "no link", "problem": "p", "reply": "hi"}]))
    settings["reddit"] = {"enabled": True, "tools_per_run": 1}
    db = {"tools": {TOOL["url"]: TOOL}}
    assert rf.find_threads(settings, db, lambda: w, config=object()) == 1  # the draft without the tool link is dropped
    assert rf.find_threads(settings, db, lambda: w, config=object()) == 0  # once a day
    assert w.calls == 1
    digest = (tmp_path / "digest.md").read_text(encoding="utf-8")
    assert "r/help: WebP help" in digest and "nothing was posted" in digest


def test_disabled_does_nothing(settings):
    settings["reddit"] = {"enabled": False}
    assert rf.find_threads(settings, {}, lambda: 1 / 0) == 0


def test_permission_error_stops_after_first_tool(tmp_path, monkeypatch, settings):
    monkeypatch.setattr(rf, "QUEUE_PATH", tmp_path / "q.json")
    monkeypatch.setattr(rf, "DIGEST_PATH", tmp_path / "digest.md")

    class NoSearch:
        calls = 0

        def _call(self, prompt, config=None):
            NoSearch.calls += 1
            raise RuntimeError("403 PERMISSION_DENIED free tier is not available")

    tools = {f"https://x.test/{i}/": {**TOOL, "url": f"https://x.test/{i}/"} for i in range(3)}
    settings["reddit"] = {"enabled": True, "tools_per_run": 3}
    assert rf.find_threads(settings, {"tools": tools}, NoSearch, config=object()) == 0
    assert NoSearch.calls == 1

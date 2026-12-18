import random

from src import daily_plan as dp
from src import scheduler

S = "x" * 400


def fake_candidates(slug):
    tools = {"a": [("a", {"name": "A new", "last_article_date": ""}), ("a", {"name": "A old", "last_article_date": "2026-12-01"})],
             "b": [("b", {"name": f"B{i}", "last_article_date": "2026-11-01"}) for i in range(5)],
             "c": []}
    return tools[slug]


def test_plan_spreads_total_over_sites_new_tools_first(monkeypatch):
    monkeypatch.setattr(dp, "candidates", fake_candidates)
    for seed in range(20):
        plan = dp.make_plan(["a", "b", "c"], 3, random.Random(seed))
        assert sum(plan.values()) == 3 and plan["c"] == 0
        assert plan["a"] >= 1  # the never-covered tool is always in today's picks


def test_plan_is_saved_and_reused(monkeypatch, tmp_path):
    monkeypatch.setattr(dp, "candidates", fake_candidates)
    monkeypatch.setattr(dp, "PLAN_PATH", tmp_path / "plan.json")
    first = dp.todays_plan(["a", "b"])
    monkeypatch.setattr(dp, "make_plan", lambda *a: 1 / 0)  # a second call must not draw again
    assert dp.todays_plan(["a", "b"]) == first


def test_site_share_overrides_per_site_range(monkeypatch, settings):
    from datetime import date

    monkeypatch.setenv("DAILY_TARGET", "0")
    assert scheduler.daily_target(settings, date(2026, 12, 18)) == 0
    monkeypatch.setenv("DAILY_TARGET", "")
    assert 2 <= scheduler.daily_target(settings, date(2026, 12, 18)) <= 3


def test_unscanned_site_can_be_picked(monkeypatch, tmp_path):
    monkeypatch.setattr(dp, "site_root", lambda slug: tmp_path / slug)
    assert len(dp.candidates("denwix")) == 3

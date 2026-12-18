from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github" / "workflows" / "daily-publisher.yml"


def load():
    data = yaml.safe_load(WF.read_text(encoding="utf-8"))
    data["on"] = data.get("on", data.get(True))  # PyYAML reads the key `on` as True
    return data


def test_triggers():
    wf = load()
    assert wf["on"]["schedule"][0]["cron"]
    assert "workflow_dispatch" in wf["on"]
    assert "dry_run" in wf["on"]["workflow_dispatch"]["inputs"]


def test_cron_matches_settings():
    import json

    settings = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    assert load()["on"]["schedule"][0]["cron"] == settings["schedule"]["cron_utc"]


def test_concurrency_timeout_permissions():
    wf = load()
    assert wf["concurrency"]["cancel-in-progress"] is False
    job = wf["jobs"]["publish"]
    assert 0 < job["timeout-minutes"] <= 150
    assert wf["permissions"]["contents"] == "write"


def test_secrets_only_via_env():
    text = WF.read_text(encoding="utf-8")
    assert "toJSON(secrets)" not in text  # never hand every secret to the script
    assert "${{ secrets.GEMINI_API_KEY }}" in text
    assert "secrets[format('{0}__DEVTO_API_KEY', matrix.prefix)] || secrets.SHARED__DEVTO_API_KEY" in text
    assert "AIza" not in text and "AQ." not in text


def test_runs_tests_and_persists_results():
    steps = load()["jobs"]["publish"]["steps"]
    runs = " ".join(s.get("run", "") for s in steps)
    assert "pytest" in runs
    assert "playwright install" in runs
    assert "git push" in runs
    assert any("upload-artifact" in s.get("uses", "") for s in steps)


def test_self_repair_steps():
    wf = load()
    crons = [c["cron"] for c in wf["on"]["schedule"]]
    assert len(crons) >= 2  # catch-up runs
    steps = wf["jobs"]["publish"]["steps"]
    run = next(s for s in steps if s.get("id") == "run")
    assert run.get("continue-on-error") is True
    assert any("Self-repair" in s.get("name", "") and "failure" in s.get("if", "") for s in steps)


def test_runs_every_site_one_at_a_time():
    job = load()["jobs"]["publish"]
    assert job["strategy"]["max-parallel"] == 1
    assert "matrix.site" in job["env"]["SITE"]

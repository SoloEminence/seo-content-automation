import json
import os

import pytest

from src import common


@pytest.fixture(autouse=True)
def no_env_file(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "ENV_FILE", tmp_path / "missing.env")


def test_site_file_overrides_base_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "SITES_DIR", tmp_path)
    (tmp_path / "other.json").write_text(json.dumps({"site": {"name": "Other", "base_url": "https://other.test/"},
                                                     "articles": {"per_day_max": 1}}), encoding="utf-8")
    s = common.load_settings(site="other")
    assert s["site"]["name"] == "Other" and s["site"]["base_url"] == "https://other.test/"
    assert s["articles"]["per_day_max"] == 1
    assert s["articles"]["min_words"] == common.load_settings(site="denwix")["articles"]["min_words"]  # rest inherited
    assert s["site"]["crawl_delay_seconds"]  # nested keys merged, not replaced


def test_unknown_site_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "SITES_DIR", tmp_path)
    with pytest.raises(SystemExit):
        common.load_settings(site="nope")


def test_secrets_never_leak_to_another_site(monkeypatch):
    for k in ("DEVTO_API_KEY", "GEMINI_API_KEY", "TUMBLR_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    secrets = {"GEMINI_API_KEY": "shared", "DEVTO_API_KEY": "denwix-key", "TUMBLR_TOKEN": "denwix-tumblr",
               "MY_SITE__DEVTO_API_KEY": "mysite-key", "OTHER__DEVTO_API_KEY": "other-key"}
    monkeypatch.setenv("SECRETS_JSON", json.dumps(secrets))
    common.apply_site_secrets("my-site")
    assert os.environ["DEVTO_API_KEY"] == "mysite-key"
    assert os.environ["GEMINI_API_KEY"] == "shared"
    assert "TUMBLR_TOKEN" not in os.environ  # Denwix's account is not used for my-site


def test_denwix_keeps_plain_secret_names(monkeypatch):
    monkeypatch.delenv("DEVTO_API_KEY", raising=False)
    monkeypatch.setenv("SECRETS_JSON", json.dumps({"DEVTO_API_KEY": "denwix-key", "OTHER__DEVTO_API_KEY": "x"}))
    common.apply_site_secrets("denwix")
    assert os.environ["DEVTO_API_KEY"] == "denwix-key"


def test_shared_accounts_fill_gaps_but_site_secret_wins(monkeypatch):
    for k in ("DEVTO_API_KEY", "MASTODON_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("SECRETS_JSON", json.dumps({"SHARED__DEVTO_API_KEY": "shared-devto", "SHARED__MASTODON_TOKEN": "shared-masto",
                                                   "MY_SITE__DEVTO_API_KEY": "own-devto"}))
    common.apply_site_secrets("my-site")
    assert os.environ["DEVTO_API_KEY"] == "own-devto"
    assert os.environ["MASTODON_TOKEN"] == "shared-masto"


def test_read_json_recovers_from_conflict_markers(tmp_path):
    p = tmp_path / "t.json"
    p.write_text('{\n  "a": 1,\n<<<<<<< Updated upstream\n  "b": "old"\n=======\n  "b": "new"\n>>>>>>> Stashed changes\n}\n', encoding="utf-8")
    assert common.read_json(p, None) == {"a": 1, "b": "new"}


def test_env_local_file_is_read(tmp_path, monkeypatch):
    for k in ("DEVTO_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    env = tmp_path / ".env.local"
    env.write_text("# comment\nGEMINI_API_KEY=g\nSHARED__DEVTO_API_KEY=\nTRYDOCSY__DEVTO_API_KEY=\"t-key\"\n", encoding="utf-8")
    monkeypatch.setattr(common, "ENV_FILE", env)
    monkeypatch.delenv("SECRETS_JSON", raising=False)
    common.apply_site_secrets("trydocsy")
    assert os.environ["DEVTO_API_KEY"] == "t-key" and os.environ["GEMINI_API_KEY"] == "g"

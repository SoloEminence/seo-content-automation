"""Shared helpers: paths, settings, JSON storage, logging with secret redaction."""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "settings.json"
SITES_DIR = ROOT / "config" / "sites"
# Which site this run is for: SITE env var, a file name in config/sites without .json. "denwix" (the default) keeps
# the original top-level data/ and articles/ folders; every other site gets its own sites/<slug>/ folder.
SITE = (os.environ.get("SITE") or "denwix").strip().lower()
if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", SITE):
    raise SystemExit(f"Invalid SITE {SITE!r}: use lowercase letters, digits and dashes")
SITE_ROOT = ROOT if SITE == "denwix" else ROOT / "sites" / SITE
DATA_DIR = SITE_ROOT / "data"
ARTICLES_DIR = SITE_ROOT / "articles"
LOGS_DIR = ROOT / "logs"
TOOLS_PATH = DATA_DIR / "tools.json"
HISTORY_PATH = DATA_DIR / "history.json"

SECRET_ENV_VARS = ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "MEDIUM_INTEGRATION_TOKEN", "DEVTO_API_KEY", "TELEGRAPH_TOKEN",
                   "BLOGGER_CLIENT_ID", "BLOGGER_CLIENT_SECRET", "BLOGGER_REFRESH_TOKEN", "WPCOM_TOKEN",
                   "GHOST_ADMIN_KEY", "TUMBLR_CONSUMER_KEY", "TUMBLR_CONSUMER_SECRET", "TUMBLR_TOKEN",
                   "TUMBLR_TOKEN_SECRET", "WRITEAS_TOKEN", "MASTODON_TOKEN", "MASTODON_API_KEY", "BLUESKY_APP_PASSWORD", "BSKY_API_KEY", "TUMBLR_API_KEY", "OAUTH_CONSUMER_KEY")


def _merge(base: dict, over: dict) -> dict:
    for k, v in over.items():
        base[k] = _merge(base.get(k, {}), v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return base


def list_sites() -> list[str]:
    return sorted(p.stem for p in SITES_DIR.glob("*.json") if not p.stem.startswith("_"))


def load_settings(path: Path | str | None = None, site: str | None = None) -> dict[str, Any]:
    """config/settings.json with config/sites/<site>.json merged on top (nested keys override one by one)."""
    with open(path or CONFIG_PATH, encoding="utf-8") as fh:
        settings = json.load(fh)
    site = site or SITE
    site_file = SITES_DIR / f"{site}.json"
    if site_file.exists():
        with open(site_file, encoding="utf-8") as fh:
            _merge(settings, json.load(fh))
    elif site != "denwix":
        raise SystemExit(f"No config for site {site!r}: create {site_file} (copy config/sites/_example.json)")
    settings["site"].setdefault("slug", site)
    settings["site"].setdefault("name", "Denwix")
    return settings


ENV_FILE = ROOT / ".env.local"


def read_env_file(path: Path) -> dict[str, str]:
    """KEY=value lines; blank lines, # comments and empty values are skipped."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            value = value.strip().strip('"').strip("'")
            if value:
                out[key.strip().removeprefix("export ").strip()] = value
    return out


def apply_site_secrets(site: str | None = None) -> None:
    """Picks this site's keys from .env.local for local runs (the GitHub workflow picks them by name itself).

    Order: <SITE>__NAME (e.g. MY_SITE__DEVTO_API_KEY), then SHARED__NAME (one account used by every site), then the
    plain NAME, which only Denwix and the Gemini keys use, so one site never posts on another site's own account."""
    secrets = json.loads(os.environ.pop("SECRETS_JSON", "") or "{}")
    if ENV_FILE.exists():  # local runs: keys kept in .env.local (never committed); same names as the GitHub secrets
        secrets = {**read_env_file(ENV_FILE), **secrets}
    if not secrets:
        return
    site = site or SITE
    prefix = re.sub(r"[^A-Z0-9]", "_", site.upper()) + "__"
    picked: dict[str, str] = {}
    for rank, keep in ((0, prefix), (1, "SHARED__"), (2, "")):
        for name, value in secrets.items():
            if keep and name.startswith(keep):
                picked.setdefault(name[len(keep):], value)
            elif not keep and "__" not in name and (site == "denwix" or name.startswith("GEMINI_API_KEY")):
                picked.setdefault(name, value)
    for name, value in picked.items():
        if value:
            os.environ.setdefault(name, value)


apply_site_secrets()
_SITE_CFG = load_settings()["site"]
SITE_NAME: str = _SITE_CFG["name"]  # brand shown in articles, captions and covers, e.g. "Denwix"
SITE_URL: str = _SITE_CFG["base_url"]
SITE_DOMAIN: str = urlparse(SITE_URL).netloc.lower().removeprefix("www.")
SITE_TAGLINE: str = _SITE_CFG.get("tagline", "free online tools")
# Call to action under each article. A directory or review site overrides these in its config/sites file.
SITE_CTA_LABEL: str = _SITE_CFG.get("cta_label", "Try it yourself")
SITE_CTA_NOTE: str = _SITE_CFG.get("cta_note", "It is free and runs in your browser.")
SITE_LINK_SENTENCE: str = _SITE_CFG.get("link_sentence", "You can try the [{name}]({url}) for free on {site}.")


def read_json(path: Path, default: Any) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        text = path.read_text(encoding="utf-8")
        if "\n=======\n" in text and "<<<<<<< " in text:
            # A `git pull --autostash` clash left conflict markers in a data file: keep this run's (stashed) side.
            fixed = re.sub(r"^<<<<<<< [^\n]*\n.*?^=======\n(.*?)^>>>>>>> [^\n]*\n", r"\1", text, flags=re.S | re.M)
            try:
                data = json.loads(fixed)
                logging.getLogger("common").warning("Resolved git conflict markers in %s", path)
                return data
            except json.JSONDecodeError:
                pass
        logging.getLogger("common").error("Corrupt JSON in %s; using default", path)
        return default


def write_json(path: Path, data: Any) -> None:
    """Atomic write so a crash never leaves a half-written history file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def slugify(text: str, max_len: int = 70) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    if len(text) > max_len:
        text = text[:max_len].rsplit("-", 1)[0]
    return text or "article"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    return utc_now().replace(microsecond=0).isoformat()


def local_now(settings: dict) -> datetime:
    return datetime.now(ZoneInfo(settings.get("schedule", {}).get("timezone", "UTC")))


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


_MD_STRIP = [
    (re.compile(r"```.*?```", re.S), " "),
    (re.compile(r"!\[[^\]]*\]\([^)]*\)"), " "),
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),
    (re.compile(r"[#>*_`|-]+"), " "),
]


def word_count(markdown: str) -> int:
    text = markdown
    for rx, rep in _MD_STRIP:
        text = rx.sub(rep, text)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’]*", text))


class SecretRedactor(logging.Filter):
    """Removes secret values (and anything that looks like a key=... param) from log records."""

    KEY_PARAM = re.compile(r"((?:key|token|api_key|access_token)=)[^&\s\"']+", re.I)
    BEARER = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.I)

    def __init__(self) -> None:
        super().__init__()
        self.secrets = [v for k in SECRET_ENV_VARS if (v := os.environ.get(k)) and len(v) >= 6]

    def redact(self, msg: str) -> str:
        for secret in self.secrets:
            msg = msg.replace(secret, "***")
        msg = self.KEY_PARAM.sub(r"\1***", msg)
        return self.BEARER.sub(r"\1***", msg)

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:  # pragma: no cover - malformed record
            return True
        record.msg = self.redact(msg)
        record.args = None
        if record.exc_info:
            # Render the traceback now so it can be redacted too.
            record.exc_text = self.redact(logging.Formatter().formatException(record.exc_info))
            record.exc_info = None
        return True


def setup_logging(level: str = "INFO") -> Path:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / f"run-{SITE}-{utc_now().strftime('%Y%m%d-%H%M%S')}.log"
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s [%(name)s] %(message)s", "%Y-%m-%dT%H:%M:%SZ")
    fmt.converter = time.gmtime
    redactor = SecretRedactor()
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level.upper())
    for handler in (logging.StreamHandler(), logging.FileHandler(log_path, encoding="utf-8")):
        handler.setFormatter(fmt)
        handler.addFilter(redactor)
        root.addHandler(handler)
    for noisy in ("urllib3", "httpx", "httpcore", "google_genai", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return log_path

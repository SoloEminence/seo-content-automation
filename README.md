# Denwix content automation

A daily job on GitHub Actions that scans [denwix.com](https://denwix.com/) for tool pages, writes 2–3 original articles with Google Gemini, takes real screenshots of the tool pages with Playwright, adds checked links back to Denwix, and publishes to Medium **only when an authorized Medium integration token exists**. Your PC does not need to be on. Everything runs on GitHub's servers.

## How a run works

1. **Scan** (`src/scanner.py`). It reads `robots.txt`, follows the sitemap, skips policy, login and contact pages and other-language copies, waits 2 s between requests and fetches at most 150 pages per run. A page is re-read only after 7 days. Tool facts (name, URL, description, features, headings, page text) are stored in `data/tools.json`, and each tool's publication status is tracked there too.
2. **Plan** (`src/scheduler.py`, `src/duplicate_detector.py`). Each day gets a fixed target of 2 or 3 articles. Tools covered in the last 21 days are skipped, and so are angles already used for a tool. Two near-identical tools (for example "PNG to JPG" and "JPG to PNG") are never picked on the same day.
3. **Write** (`src/gemini_writer.py`). Gemini receives only the scanned facts. The prompt forbids invented features, statistics, competitor comparisons and hype. Drafts that are too short or have missing sections are sent back once with feedback. Titles and article bodies are checked against the history (title similarity plus MinHash content similarity), and a draft that is too close to an earlier one is rejected.
4. **Links** (`src/backlink_manager.py`). Only Denwix URLs that the scanner actually found are kept. Every link is checked for HTTP 200. Foreign, invented, dead, repeated or excess links are turned back into plain text. If the main tool is not linked, one link is added to the conclusion.
5. **Screenshots** (`src/screenshot_capture.py`). Chromium opens the tool page and captures the visible interface, the main tool panel and a full-page view. It never types into or submits a tool. Images are resized to 1600 px and optimized with Pillow. Alt text stays under 125 characters. Each image goes where the article talks about it.
6. **Save**. Files are written to `articles/<tool>/<date>-<title>/`:
   ```
   article.md      # front matter + article
   medium.md       # Medium-ready version (title, subtitle, AI-assistance note)
   meta.json       # tags, link report, quality warnings, screenshots
   screenshots/    # tool-interface.png, tool-panel.png, full-page.png
   ```
7. **Publish** (`src/medium_publisher.py`). See below. An article counts as `published` only when Medium answers `201` with a post URL.
8. **Persist**. The workflow commits `articles/`, `data/` and `logs/` back to the repo and also uploads them as a run artifact (kept 30 days).

## Medium: what is and isn't possible

Findings as of December 2026:

- Medium's official REST API ([github.com/Medium/medium-api-docs](https://github.com/Medium/medium-api-docs)) is archived, and **Medium no longer issues new integration tokens**. Tokens created before that still work.
- Logging in with a browser robot, using private endpoints or getting around Medium's login and CAPTCHA protections is not authorized, so this project doesn't do any of those.

The result:

| Your situation | What happens |
|---|---|
| You have an old Medium integration token and add it as `MEDIUM_INTEGRATION_TOKEN` | Screenshots are uploaded through `POST /v1/images` and the article is created through `POST /v1/users/{id}/posts` with title, markdown content, tags, license and optional canonical URL. The history records `published` (or `medium_draft` if `publish_status` is `draft`) and the Medium URL. |
| No token, or Medium rejects it | The article is saved as `medium.md` with its screenshots in the repo. The history records `publish_unavailable` with the exact reason, which also appears in the run summary. Nothing is reported as published. |

If you publish a saved article by hand: open `medium.md`, paste it into a new Medium story and upload the images from `screenshots/`. You can also use Medium's **Import a story** with a public URL.

Medium's rules ask for AI-assisted writing to be disclosed. Each `medium.md` ends with a short note saying so (`articles.ai_disclosure` in settings).

## Article layout, screenshots and checks

- **Layout:** title, subtitle, a short intro, a *Key takeaways* list, at least one table built from the tool's
  documented facts, how-to sections, FAQ and conclusion. Every article gets a 1000x420 cover (`screenshots/cover.png`).
- **Screenshots** are real captures of the live page, never mockups. Each one sits in its own section with a
  numbered caption (*Figure 1: ...*), never two in a row. Highlights are drawn on the live page before capture:
  - the tool card is outlined as **Main tool area** (only when it fits fully in the frame);
  - the button that runs the tool (Convert, Generate, Analyse...) is marked **Click: <its real text>**;
    Copy, Clear, Download, Swap and sample buttons are never chosen;
  - tools that work as you type have no run button, so the input box or upload area is marked instead;
  - the guide shot marks the section heading. Cookie banners and floating buttons are hidden, nothing is clicked.
  Alt text and captions say exactly what is highlighted. Use the **Screenshot preview** workflow to check any page.
- **Pre-publish checker** (`src/prepublish_checker.py`) runs before every post and blocks it on any error: title
  length, word count, section count, H1 in body, unclosed code, leftover markers or placeholders, missing
  disclosure, image files and hosted image/cover URLs (HTTP 200 image), alt text, back-to-back images, every link is
  Denwix and live, at least one Denwix link, and no near-identical title already on the dev.to account. The report
  is saved in `meta.json` (`prepublish_check`).

## Self-repair

- A failed article is replaced by the next topic, so the daily count is still met (spare topics are planned).
- Each run first retries, for up to 7 days and 3 tries, any article whose publish or check failed.
- Each run updates older dev.to posts that went out without screenshots.
- If the main step fails, the workflow waits 2 minutes and retries with the stored site data.
- Two catch-up runs (14:00 and 19:00 PKT) only make up articles the morning run missed.
- Retired Gemini models are replaced automatically by the newest available flash model.

## Running it for more than one site

Every site gets its own file in `config/sites/`: questloops, trydocsy, freeimgenai, bilivideodownloader and
strikethroughtext. `xtools.json` (xtools.questloops.com) is skipped on purpose. `denwix.json` is switched off (`"enabled": false`) and only keeps its old
articles and blog in place. Copy
`config/sites/_example.json` to `config/sites/<slug>.json` (lowercase letters, digits, dashes) to add another.
That file only holds what differs from `config/settings.json`: at least `site.name`, `site.base_url`,
`articles.ai_disclosure_text` and `blog` (title, description, and `url` ending in `/<slug>/`). Set
`"enabled": false` to pause a site.

- **How much gets posted:** 2-3 articles a day **in total across all sites** (`daily_total` in settings.json).
  Each morning the plan picks that many tools at random from every site, tools nobody has written about yet
  first, and saves it in `data/daily_plan.json`. So if you add 10 new tools across your sites, they go out 2-3 a
  day until all of them have an article, then the plan keeps rotating through older tools with new angles.
  Articles are written on the day they go out, so screenshots and links are fresh and the Gemini quota is spread out.
- **Daily run:** the publisher runs every enabled site one after another with its share of the plan (often 0).
  Sites with 0 still retry failed posts, cross-post and look for Reddit threads. To run one site by hand, fill in
  **site** when you start the workflow; it then uses that site's `articles.per_day_min/max`.
- **Files:** Denwix keeps `articles/` and `data/`. Every other site writes to `sites/<slug>/articles/` and
  `sites/<slug>/data/`, so cooldowns, history and duplicate checks are separate for each site.
- **Blog:** GitHub Pages serves Denwix at the root and every other site under `/<slug>/`.
- **Links:** the link checker only allows links to the site the article is about.
- **Secrets:** the Gemini keys are shared. For the posting accounts, a site looks for `<SLUG>__<NAME>` first
  (dashes become underscores, e.g. `MY_SITE__DEVTO_API_KEY`), then `SHARED__<NAME>` (one account that posts for
  every site, e.g. `SHARED__MASTODON_TOKEN`), and Denwix finally the plain name. A site with neither skips that
  platform, so a site never posts on another site's own account by accident.
- **Locally:** `SITE=<slug> python -m src.main --dry-run` (PowerShell: `$env:SITE="<slug>"; python -m src.main --dry-run`).
  `python -m src.daily_plan` prints today's plan.
- **Health check:** raises a GitHub issue when no site has published on dev.to for 2 days.

## Keys and accounts (.env.local)

Keep every key in `.env.local` in the project folder. Git ignores it, so it never leaves your computer. Each line
says where to get that key. Local runs read it automatically. The daily run on GitHub can't see the file, so after
filling it in, copy the filled lines to the repo's GitHub secrets (PowerShell, from the project folder, logged in with
`gh auth login`):

```powershell
Get-Content .env.local | Where-Object { $_ -match '^[A-Z0-9_]+=.+' } | Set-Content .env.github; gh secret set -f .env.github --repo SoloEminence/seo-content-automation; Remove-Item .env.github
```

Run it again whenever you change a key.

## Writing style (no AI slop)

The writer follows the humanizer rules: no em or en dashes (any left are replaced automatically), plain words
instead of AI vocabulary (delve, pivotal, seamless, robust, testament...), no "it's not just X, it's Y", no forced
groups of three, no "let's dive in", no generic upbeat endings, sentence-case headings, no emojis. A draft with three
or more of the phrases in `BANNED_PHRASES` (`src/gemini_writer.py`) is sent back for a rewrite.

## Reddit: threads to answer by hand

Every day each site checks 2 of its tools (the ones checked longest ago) for Reddit threads from the last 30 days
where someone has a problem that tool solves. It uses Gemini with Google Search, so **no Reddit API credentials
are needed**. Each thread gets a drafted reply that answers the question first and mentions the tool once with a
disclosure. They are listed in `reddit-opportunities.md` (other sites: `sites/<slug>/reddit-opportunities.md`).

**Nothing is posted automatically.** Open the thread, check it is real and still open, read the subreddit's rules,
make the reply sound like you, and post it from your own account. Then set the thread's `status` to `done` (or
`skip`) in `data/reddit_queue.json`. Replying where someone asked for exactly this is welcome on Reddit; dropping
links automatically is what gets accounts and domains banned. Turn it off with `"reddit": {"enabled": false}`.

Optional: `.mcp.json` also adds [reddit-mcp-buddy](https://github.com/karanb192/reddit-mcp-buddy) for browsing
Reddit from Claude Code, but it needs a Reddit app that Reddit has already approved (new API access closed on
2026-10-31).

## Setup (one time)

### 1. GitHub secrets

Go to **Repository → Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Required | Value |
|---|---|---|
| `GEMINI_API_KEY` | yes | A key from [Google AI Studio](https://aistudio.google.com/apikey) |
| `MEDIUM_INTEGRATION_TOKEN` | no | Only an existing Medium integration token (Medium → Settings → Security and apps → Integration tokens, if your account still shows it) |

Or set them from a terminal with the GitHub CLI. It prompts for the value, so the value never shows up in shell history:

```powershell
gh secret set GEMINI_API_KEY --repo SoloEminence/seo-content-automation
```

Secrets reach the code only as environment variables. The logger hides their values (and any `key=`, `token=` or `Bearer …` text) in every log line and traceback. Never commit a key to the repo.

### 2. Firewall

The scanner and the link checker identify themselves with the user agent `DenwixSeoChecker/1.0`, which the Denwix firewall treats as friendly. If GitHub's IP ranges get blocked anyway, the run log shows `robots.txt returned 403`, and the job then keeps working from the stored `data/tools.json` instead of crawling.

### 3. Test it

Go to **Actions → Daily Denwix publisher → Run workflow**. `dry_run` is on by default: articles and screenshots are created and committed, and nothing is published. Set `count` to `1` for a quick test.

## Schedule

The job runs every day at **10:00 Asia/Karachi** (`cron: "0 5 * * *"`, since GitHub cron uses UTC). To change the time, edit the cron line in `.github/workflows/daily-publisher.yml` and `schedule.cron_utc` in `config/settings.json`. A test checks that the two match. Two runs never overlap (`concurrency`). The whole job times out after 90 minutes, and generation alone after 70.

## Configuration (`config/settings.json`)

| Key | Meaning |
|---|---|
| `articles.per_day_min` / `per_day_max` | Daily target (2–3). A second run on the same day only makes up the difference. |
| `articles.min_words` / `max_words` | Article length (default 1200–1800) |
| `articles.language` | Article language |
| `articles.max_links_per_article`, `related_tools_per_article` | Link limits |
| `articles.angles`, `intro_styles` | Topic angles and opening styles, rotated to keep articles different |
| `gemini.model`, `fallback_models` | Gemini model (default `gemini-3.8-flash`, falls back to `gemini-3.7-flash` and `gemini-3.5-flash`; if all are retired the newest Flash model is picked automatically) |
| `gemini.max_retries`, `initial_backoff_seconds`, `request_spacing_seconds` | Rate-limit handling (exponential backoff on 429/5xx, pause between articles) |
| `screenshots.width` / `height` / `format` / `quality` / `max_width` | Screenshot resolution and format (`png`, `jpeg`, `webp`; Medium accepts png/jpeg/gif only) |
| `screenshots.full_page`, `embed_full_page` | Capture a full-page image; embed it in the article or only keep it in the folder |
| `duplicates.tool_cooldown_days` | Days before the same tool can be covered again (21) |
| `duplicates.*_threshold` | Similarity limits for titles, content and same-day tools |
| `publishing.destinations` | `["medium"]`, or `[]` to only save files |
| `publishing.medium.publish_status` | `public`, `draft` or `unlisted` |
| `publishing.medium.canonical_url` | Optional canonical URL for Medium posts |
| `schedule.timezone`, `daily_time`, `cron_utc` | Asia/Karachi, 10:00, `0 5 * * *` |
| `site.*` | Crawl delay, pages per run, rescan interval, excluded paths and languages |

## Command line (as used by the workflow)

```
python -m src.main                # daily run
python -m src.main --dry-run      # never publish
python -m src.main --count 1      # override article count
python -m src.main --scan-only    # only refresh data/tools.json
python -m src.main --skip-scan    # use stored tools database
python -m pytest -q               # tests
```

## Files

```
.github/workflows/daily-publisher.yml   schedule, tests, run, commit, artifact
src/scanner.py            robots.txt + sitemap crawl, fact extraction
src/gemini_writer.py      prompt, retries, model fallback, quality checks
src/backlink_manager.py   related tools, link verification and clean-up
src/screenshot_capture.py Playwright capture + Pillow optimisation + alt text
src/duplicate_detector.py cooldowns, angle reuse, title/content similarity
src/medium_publisher.py   official Medium API only
src/scheduler.py          daily target and topic plan
src/article_builder.py    screenshot placement, article.md / medium.md, format checks
src/main.py               orchestration, history, run summary
data/tools.json           discovered tools and their publication status
data/history.json         every article: tool, angle, title, status, reason, Medium URL
logs/                     timestamped run logs (secrets redacted)
tests/                    scanner, Gemini, links, screenshots, duplicates, formatting, Medium, workflow
```

## Error handling

| Problem | Behaviour |
|---|---|
| Gemini 429 / 5xx / timeout | Up to 5 retries with exponential backoff, then the fallback model |
| Bad Gemini key (401/403) | Stops at once with a clear message; the run is marked failed |
| Website down or blocked | Keeps the stored tools database; skips crawling |
| Dead or invented link | Removed. If the main tool URL itself is unreachable, the article is skipped. |
| Browser or screenshot failure | The article is saved without images and the error is logged |
| Medium unavailable or failing | Files stay in the repo; status `publish_unavailable` / `publish_failed` with the reason |
| Push conflict | `git pull --rebase` and up to 3 retries |

The run's exit code is non-zero when no article could be created, so GitHub flags the run and emails you.

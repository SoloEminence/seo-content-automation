"""Turns a generated article + screenshots into article.md / medium.md files."""
from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path

from .common import SITE_NAME

MARKERS = {
    "[[SCREENSHOT_INTERFACE]]": "tool-interface",
    "[[SCREENSHOT_DETAIL]]": "tool-panel",
    "[[SCREENSHOT_GUIDE]]": "page-guide",
}
CAPTIONS = {  # several wordings per shot; each article picks its own so captions are not repeated everywhere
    "tool-interface": ["The {name} on {site}, as it looks when the page opens",
                       "First view of the {name} page on {site}",
                       "What you see when you open the {name} on {site}",
                       "Opening screen of the {site} {name}"],
    "tool-panel": ["The main working area of the {name}",
                   "Close-up of the {name} controls",
                   "Where the work happens in the {name}",
                   "The {name} panel up close"],
    "page-guide": ["The guide section on the {name} page",
                   "Help text further down the {name} page",
                   "Built-in guidance on the {name} page",
                   "The how-to part of the {name} page"],
    "full-page": ["Full page view of the {name}", "The whole {name} page", "Complete {name} page on {site}",
                  "Everything on the {name} page"],
}
ORDER = ["tool-interface", "tool-panel", "page-guide"]


def image_block(shot: dict, tool_name: str, article_dir: Path, number: int) -> str:
    rel = Path(shot["path"]).relative_to(article_dir).as_posix()
    options = CAPTIONS.get(shot["kind"], ["{name}"])
    pick = int(hashlib.md5(article_dir.name.encode()).hexdigest(), 16) % len(options)
    caption = options[pick].format(name=tool_name, site=SITE_NAME)
    if shot.get("highlights"):
        caption += " (highlighted: " + ", ".join(shot["highlights"]) + ")"
    return f"![{shot['alt']}]({rel})\n*Figure {number}: {caption}.*"


def _section_spans(markdown: str) -> list[tuple[int, int]]:
    """(start, end) of every '## ' section."""
    heads = [m.start() for m in re.finditer(r"^## ", markdown, re.M)]
    return [(s, heads[i + 1] if i + 1 < len(heads) else len(markdown)) for i, s in enumerate(heads)]


def _after_first_paragraph(markdown: str, start: int, end: int) -> int | None:
    m = re.compile(r"^##[^\n]*\n+([^\n#!|>*-].*?\n)(?=\n|\Z)", re.M | re.S).search(markdown, start, end)
    return m.end(1) if m else None


def insert_screenshots(markdown: str, shots: list[dict], tool_name: str, article_dir: Path,
                       embed_full_page: bool = False) -> str:
    """Spread screenshots through the article: at the writer's markers, otherwise one per
    section (first, middle, later) and never two in a row."""
    by_kind = {s["kind"]: s for s in shots}
    if embed_full_page and "full-page" in by_kind and "page-guide" not in by_kind:
        by_kind["page-guide"] = by_kind["full-page"]
    pending = [k for k in ORDER if k in by_kind]
    placed: list[str] = []

    # 1) markers chosen by the writer, kept only when the shot exists
    for marker, kind in MARKERS.items():
        if marker in markdown and kind in pending:
            markdown = markdown.replace(marker, f"@@IMG:{kind}@@", 1)
            pending.remove(kind)
            placed.append(kind)
        markdown = markdown.replace(marker, "")

    # 2) the rest: spread over sections that do not already hold an image
    if pending:
        spans = [s for s in _section_spans(markdown) if "@@IMG:" not in markdown[s[0]:s[1]]
                 and not re.search(r"faq|frequently|conclusion|final|summary", markdown[s[0]:s[0] + 80], re.I)]
        if spans:
            step = max(1, len(spans) // (len(pending) + 1))
            targets = [spans[min(len(spans) - 1, step * (i + 1) - 1 if i else 0)] for i in range(len(pending))]
            used: set[tuple[int, int]] = set()
            pairs = []
            for kind, span in zip(pending, targets):
                if span not in used:  # one image per section, so two never sit together
                    used.add(span)
                    pairs.append((kind, span))
            for kind, (start, end) in sorted(pairs, key=lambda t: -t[1][0]):
                pos = _after_first_paragraph(markdown, start, end)
                if pos is None:
                    pos = end
                markdown = markdown[:pos].rstrip("\n") + f"\n\n@@IMG:{kind}@@\n\n" + markdown[pos:].lstrip("\n")
                placed.append(kind)

    # never two images back to back: keep the first of any adjacent pair
    while re.search(r"@@IMG:[a-z-]+@@\s*\n+@@IMG:[a-z-]+@@", markdown):
        markdown = re.sub(r"(@@IMG:[a-z-]+@@)\s*\n+@@IMG:[a-z-]+@@", r"\1", markdown, count=1)

    # 3) number figures in reading order
    number = 0

    def render(m: re.Match) -> str:
        nonlocal number
        number += 1
        return image_block(by_kind[m.group(1)], tool_name, article_dir, number)

    markdown = re.sub(r"@@IMG:([a-z-]+)@@", render, markdown)
    return re.sub(r"\n{3,}", "\n\n", markdown).strip() + "\n"


def _yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def front_matter(meta: dict) -> str:
    lines = ["---"]
    for key, value in meta.items():
        if isinstance(value, list):
            lines.append(f"{key}: [{', '.join(_yaml_str(str(v)) for v in value)}]")
        elif value is None:
            lines.append(f"{key}: null")
        else:
            lines.append(f"{key}: {_yaml_str(str(value))}")
    lines.append("---")
    return "\n".join(lines)


def build_article_md(article: dict, body: str, meta: dict) -> str:
    return f"{front_matter(meta)}\n\n# {article['title']}\n\n*{article['subtitle']}*\n\n{body}"


def build_medium_md(article: dict, body: str, disclosure: str | None) -> str:
    out = f"# {article['title']}\n\n## {article['subtitle']}\n\n{body.strip()}\n"
    if disclosure:
        out += f"\n---\n\n*{disclosure}*\n"
    return out


def check_article_format(text: str) -> list[str]:
    """Final checks on the finished markdown file."""
    problems = []
    if text.count("\n# ") + (1 if text.startswith("# ") else 0) > 1:
        problems.append("more than one H1")
    if "[[SCREENSHOT" in text or "@@IMG:" in text:
        problems.append("unreplaced screenshot marker")
    for m in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", text):
        if not m.group(1).strip():
            problems.append(f"image without alt text: {m.group(2)}")
        if len(m.group(1)) > 125:
            problems.append(f"alt text over 125 characters: {m.group(2)}")
    if text.count("```") % 2:
        problems.append("unclosed code block")
    if re.search(r"!\[[^\]]*\]\([^)]*\)\s*\n\*[^\n]*\*\s*\n+!\[", text):
        problems.append("two screenshots in a row")
    return problems

"""Turns a generated article + screenshots into article.md / medium.md files."""
from __future__ import annotations

import json
import re
from pathlib import Path

MARKERS = {"[[SCREENSHOT_INTERFACE]]": "tool-interface", "[[SCREENSHOT_DETAIL]]": "tool-panel"}
CAPTIONS = {
    "tool-interface": "The {name} as it opens on Denwix.",
    "tool-panel": "The main working area of the {name}.",
    "full-page": "Full page view of the {name}.",
}


def image_block(shot: dict, tool_name: str, article_dir: Path) -> str:
    rel = Path(shot["path"]).relative_to(article_dir).as_posix()
    caption = CAPTIONS.get(shot["kind"], "{name}").format(name=tool_name)
    return f"![{shot['alt']}]({rel})\n*{caption}*"


def insert_screenshots(markdown: str, shots: list[dict], tool_name: str, article_dir: Path, embed_full_page: bool = False) -> str:
    """Place each screenshot where the text talks about it (markers), never stacked at the end."""
    by_kind = {s["kind"]: s for s in shots}
    if "tool-panel" not in by_kind and embed_full_page and "full-page" in by_kind:
        by_kind["tool-panel"] = by_kind["full-page"]
    used: set[str] = set()

    for marker, kind in MARKERS.items():
        shot = by_kind.get(kind)
        if marker in markdown and shot and kind not in used:
            markdown = markdown.replace(marker, image_block(shot, tool_name, article_dir), 1)
            used.add(kind)
        markdown = markdown.replace(marker, "")

    if "tool-interface" in by_kind and "tool-interface" not in used:
        # No marker: put it after the first paragraph of the first section.
        m = re.search(r"^##[^\n]*\n+([^\n#!].*?\n)(?=\n|\Z)", markdown, re.M | re.S)
        block = image_block(by_kind["tool-interface"], tool_name, article_dir)
        if m:
            markdown = markdown[: m.end(1)] + "\n" + block + "\n" + markdown[m.end(1):]
        else:
            markdown = block + "\n\n" + markdown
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
    if "[[SCREENSHOT" in text:
        problems.append("unreplaced screenshot marker")
    for m in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", text):
        if not m.group(1).strip():
            problems.append(f"image without alt text: {m.group(2)}")
        if len(m.group(1)) > 125:
            problems.append(f"alt text over 125 characters: {m.group(2)}")
    if text.count("```") % 2:
        problems.append("unclosed code block")
    return problems

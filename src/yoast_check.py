"""Yoast-style focus keyphrase checks (same rules as the owner's local humanize/yoast.py).

The focus keyphrase must appear in: the SEO title, the meta description, the first paragraph and at least two
subheadings; keyword density must be within range (0.5-3%, or 0.2-3% for phrases of 4+ words) with 3+ uses.
Extra Yoast basics: meta description 120-156 characters, title at most 60 characters is preferred (warning only).
"""
from __future__ import annotations

import re

NOT_PROSE = re.compile(r"^(#|\||-\s|\*\s|\d+\.\s|>|!\[|\*figure|\[\[|---|\*\*key takeaways)", re.I)


def words_of(phrase: str) -> list[str]:
    return [w for w in re.findall(r"\w+", phrase.lower()) if w]


def has_kp(text: str, kp: str) -> bool:
    """The phrase itself, or all its words (Yoast also accepts word order changes)."""
    low = text.lower()
    if kp in low:
        return True
    ws = words_of(kp)
    return bool(ws) and all(re.search(r"\b" + re.escape(w) + r"\b", low) for w in ws)


def plain(markdown_text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", markdown_text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[*_`]", "", text)


def check(focus: str, title: str, meta: str, body: str) -> dict:
    kp = focus.strip().lower()
    lines = plain(body).split("\n")
    heads = [l for l in lines if re.match(r"^#{2,6}\s", l)]
    prose = [l.strip() for l in lines if l.strip() and not NOT_PROSE.match(l.strip())]
    first_para = prose[0] if prose else ""
    text = " ".join(l for l in lines if not l.strip().startswith("|")).lower()
    total = max(1, len(text.split()))
    occ = len(re.findall(r"\b" + re.escape(kp) + r"\b", text)) if kp else 0
    ws = words_of(kp)
    if occ == 0 and ws:
        occ = min(len(re.findall(r"\b" + re.escape(w) + r"\b", text)) for w in ws)
    density = round(occ / total * 100, 2)
    floor = 0.2 if len(ws) >= 4 else 0.5
    checks = {
        "keyphrase_in_title": bool(kp) and has_kp(title, kp),
        "keyphrase_in_meta": bool(kp) and has_kp(meta, kp),
        "keyphrase_in_first_paragraph": bool(kp) and has_kp(first_para, kp),
        "keyphrase_in_2plus_subheadings": sum(1 for h in heads if has_kp(h, kp)) >= 2,
        "density_ok": floor <= density <= 3.0 and occ >= 3,
        "meta_length_ok": 120 <= len(meta) <= 156,
    }
    gaps = [k for k, v in checks.items() if not v]
    warnings = [f"title is {len(title)} characters (Yoast prefers 60 or fewer)"] if len(title) > 60 else []
    return {"ok": not gaps, "focus_keyphrase": focus, "density": density, "uses": occ, "checks": checks,
            "gaps": gaps, "warnings": warnings}


FIX_HINTS = {
    "keyphrase_in_title": "put the focus keyphrase in the title",
    "keyphrase_in_meta": "put the focus keyphrase in the meta description",
    "keyphrase_in_first_paragraph": "use the focus keyphrase in the first paragraph",
    "keyphrase_in_2plus_subheadings": "use the focus keyphrase (or all its words) in at least two '## ' headings",
    "density_ok": "use the focus keyphrase naturally 3+ times so density is 0.5-3% (never stuffing)",
    "meta_length_ok": "make the meta description 120-156 characters",
}


def feedback(result: dict) -> str:
    return "; ".join(FIX_HINTS[g] for g in result["gaps"]) + (
        f" (density now {result['density']}%, {result['uses']} uses)" if "density_ok" in result["gaps"] else "")

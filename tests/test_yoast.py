from src.yoast_check import check

GOOD = """Converting a webp to jpg file takes seconds with the right tool. Here is how webp to jpg works.

**Key takeaways**
- one

## Why webp to jpg matters

Text about formats and webp to jpg in daily work. """ + "filler words here " * 60 + """

## Steps for webp to jpg

More text. """ + "other words again " * 60 + """

## Conclusion

Done.
"""


def test_good_article_passes():
    meta = "Learn webp to jpg conversion in your browser: batch files, pick quality and backgrounds, and get files that open everywhere fast."
    y = check("webp to jpg", "WebP to JPG: A Quick Guide", meta, GOOD)
    assert y["ok"], y


def test_gaps_reported():
    y = check("webp to jpg", "Image guide", "Short meta.", "Intro without it.\n\n## A\n\nx\n\n## B\n\ny")
    assert {"keyphrase_in_title", "keyphrase_in_meta", "keyphrase_in_first_paragraph",
            "keyphrase_in_2plus_subheadings", "density_ok", "meta_length_ok"} <= set(y["gaps"])

from src.common import read_json
from src.scanner import DenwixScanner, clean_tool_name, extract_page

BASE = "https://denwix.com/"


def test_extract_tool_page(tool_html):
    info = extract_page(BASE + "image-converter/", tool_html, ["^/blog/"])
    assert info["kind"] == "tool"
    assert info["name"] == "Image Converter"
    assert info["meta_description"].startswith("Convert images")
    assert "Batch conversion of multiple images at once" in info["features"]
    assert "How to use it" in info["headings"]
    assert "press Convert" in info["summary"]


def test_extract_blog_page(blog_html):
    info = extract_page(BASE + "how-to-compress-images/", blog_html, ["^/how-to-"])
    assert info["kind"] == "article"


def test_h1_tagline_not_part_of_name():
    html = ("<html><head><title>Something else</title></head><body><main><h1>PNG to JPG Converter "
            "<span>Lighter Files, With the Background You Pick</span></h1><textarea></textarea></main></body></html>")
    assert extract_page(BASE + "png-to-jpg-converter/", html)["name"] == "PNG to JPG Converter"
    html2 = "<html><body><main><h1><span>Image Converter</span> <small>Every Format</small></h1></main></body></html>"
    assert extract_page(BASE + "image-converter/", html2)["name"] == "Image Converter"


def test_clean_tool_name():
    assert clean_tool_name("PNG to JPG Converter - Free | Denwix") == "PNG to JPG Converter"


def test_url_filtering(settings, fake_fetcher_cls, tmp_path):
    sc = DenwixScanner(settings, fake_fetcher_cls({}), tools_path=tmp_path / "tools.json")
    assert sc.is_relevant(BASE + "image-converter/")
    assert sc.is_relevant(BASE + "border-radius-generator/")  # contains "order" but is a tool
    for bad in ("privacy-policy/", "contact-us/", "es/image-converter/", "author/admin/", "register/", ""):
        assert not sc.is_relevant(sc.normalize(BASE + bad) or BASE), bad
    assert sc.normalize(BASE + "logo.png") is None
    assert sc.normalize("https://other.com/x/") is None
    assert sc.normalize(BASE + "qr-code-generator") == BASE + "qr-code-generator/"


def test_full_scan_respects_robots(settings, fake_fetcher_cls, tool_html, blog_html, tmp_path):
    robots = f"User-agent: *\nDisallow: /secret-tool/\nSitemap: {BASE}wp-sitemap.xml\n"
    index = f"<sitemapindex><sitemap><loc>{BASE}wp-sitemap-posts-page-1.xml</loc></sitemap>" \
            f"<sitemap><loc>{BASE}wp-sitemap-users-1.xml</loc></sitemap></sitemapindex>"
    urls = ["image-converter/", "secret-tool/", "privacy-policy/", "how-to-compress-images/"]
    pages_xml = "<urlset>" + "".join(f"<url><loc>{BASE}{u}</loc></url>" for u in urls) + "</urlset>"
    fetcher = fake_fetcher_cls({
        BASE + "robots.txt": robots,
        BASE + "wp-sitemap.xml": index,
        BASE + "wp-sitemap-posts-page-1.xml": pages_xml,
        BASE + "image-converter/": tool_html,
        BASE + "secret-tool/": tool_html,
        BASE + "how-to-compress-images/": blog_html,
    })
    path = tmp_path / "tools.json"
    db = DenwixScanner(settings, fetcher, tools_path=path).run()
    assert list(db["tools"]) == [BASE + "image-converter/"]
    assert BASE + "how-to-compress-images/" in db["site_articles"]
    assert BASE + "secret-tool/" not in fetcher.requested  # robots.txt respected
    assert BASE + "privacy-policy/" not in fetcher.requested  # irrelevant page never fetched
    assert BASE + "wp-sitemap-users-1.xml" not in fetcher.requested
    tool = read_json(path, {})["tools"][BASE + "image-converter/"]
    for key in ("name", "url", "description", "features", "last_scanned", "publication_status", "last_article_date"):
        assert key in tool
    assert tool["publication_status"] == "not_published"


def test_robots_forbidden_stops_crawl(settings, fake_fetcher_cls, fake_response_cls, tmp_path):
    fetcher = fake_fetcher_cls({BASE + "robots.txt": fake_response_cls(403, "Forbidden")})
    db = DenwixScanner(settings, fetcher, tools_path=tmp_path / "t.json").run()
    assert fetcher.requested == [BASE + "robots.txt"]
    assert db["last_scan_error"] == "robots.txt access denied"

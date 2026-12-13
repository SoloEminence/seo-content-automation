from src.devto_publisher import DevtoPublisher, devto_tags, prepare_body


class Resp:
    def __init__(self, status, data=None, text=""):
        self.status_code = status
        self._data = data
        self.text = text
        self.headers = {}

    def json(self):
        return self._data


class Session:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kw):
        self.calls.append((method, url, kw))
        return self.responses.pop(0)


def pub(settings, key, responses):
    return DevtoPublisher(settings, api_key=key, session=Session(responses), sleep=lambda s: None)


BODY = "Intro\n\n![alt text](screenshots/tool-interface.png)\n*Caption.*\n\nMore text."


def test_tags_are_devto_safe():
    assert devto_tags(["Image Conversion", "jpg to webp", "WebP", "web-performance", "extra"]) == \
        ["imageconversion", "jpgtowebp", "webp", "webperformance"]


def test_images_removed_without_base_url_and_linked_with_it():
    assert "screenshots" not in prepare_body(BODY, "") and "Caption" not in prepare_body(BODY, "")
    linked = prepare_body(BODY, "https://raw.example.com/repo/main/articles/x/")
    assert "![alt text](https://raw.example.com/repo/main/articles/x/screenshots/tool-interface.png)" in linked
    assert "*Caption.*" in linked


def test_no_key_is_unavailable(settings):
    r = pub(settings, "", []).publish("T", "b", [])
    assert not r.success and r.status == "unavailable"


def test_publish_success(settings):
    p = pub(settings, "k", [Resp(200, {"id": 1}), Resp(201, {"id": 9, "url": "https://dev.to/u/t-9", "published": True})])
    r = p.publish("Title", BODY, ["WebP"], "desc")
    assert r.success and r.url == "https://dev.to/u/t-9" and r.details["publishStatus"] == "public"
    sent = p.session.calls[-1][2]["json"]["article"]
    assert sent["tags"] == ["webp"] and sent["published"] is True and "screenshots/" not in sent["body_markdown"]


def test_rejected_key_and_api_error(settings):
    assert "401" in pub(settings, "k", [Resp(401)]).publish("T", "b", []).reason
    r = pub(settings, "k", [Resp(200, {}), Resp(422, text="Title has already been used")]).publish("T", "b", [])
    assert not r.success and r.status == "failed" and "422" in r.reason

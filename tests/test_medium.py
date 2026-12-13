from src.medium_publisher import NO_TOKEN_REASON, MediumPublisher


class Resp:
    def __init__(self, status, data=None, text=""):
        self.status_code = status
        self._data = data
        self.text = text

    def json(self):
        return self._data


class Session:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kw):
        self.calls.append((method, url, kw))
        return self.responses.pop(0)


def pub(settings, token, responses):
    return MediumPublisher(settings, token=token, session=Session(responses), sleep=lambda s: None)


def test_no_token_is_unavailable_not_published(settings, tmp_path):
    p = pub(settings, "", [])
    r = p.publish("T", "body", ["a"], tmp_path)
    assert not r.success and r.status == "unavailable" and r.reason == NO_TOKEN_REASON
    assert p.session.calls == []


def test_invalid_token(settings, tmp_path):
    r = pub(settings, "tok", [Resp(401)]).publish("T", "b", [], tmp_path)
    assert not r.success and "401" in r.reason


def test_success_requires_201_with_url(settings, tmp_path):
    (tmp_path / "screenshots").mkdir()
    (tmp_path / "screenshots" / "tool-interface.png").write_bytes(b"\x89PNG fake")
    responses = [Resp(200, {"data": {"id": "u1"}}),
                 Resp(201, {"data": {"url": "https://cdn-images-1.medium.com/x.png"}}),
                 Resp(201, {"data": {"id": "p1", "url": "https://medium.com/@u/p1", "publishStatus": "public"}})]
    p = pub(settings, "tok", responses)
    r = p.publish("Title", "Text\n\n![alt](screenshots/tool-interface.png)\n", ["one", "two"], tmp_path)
    assert r.success and r.url == "https://medium.com/@u/p1"
    method, url, kw = p.session.calls[-1]
    assert url.endswith("/users/u1/posts")
    assert "https://cdn-images-1.medium.com/x.png" in kw["json"]["content"]
    assert kw["json"]["contentFormat"] == "markdown"
    assert "tok" not in str(kw["json"])  # token only travels in the Authorization header


def test_api_error_is_failure(settings, tmp_path):
    r = pub(settings, "tok", [Resp(200, {"data": {"id": "u1"}}), Resp(400, text="bad request")]).publish("T", "b", [], tmp_path)
    assert not r.success and r.status == "failed" and "400" in r.reason


def test_201_without_url_is_not_success(settings, tmp_path):
    r = pub(settings, "tok", [Resp(200, {"data": {"id": "u1"}}), Resp(201, {"data": {}})]).publish("T", "b", [], tmp_path)
    assert not r.success


def test_retries_on_server_error(settings, tmp_path):
    p = pub(settings, "tok", [Resp(503), Resp(200, {"data": {"id": "u1"}}),
                              Resp(201, {"data": {"id": "p", "url": "https://medium.com/p", "publishStatus": "draft"}})])
    r = p.publish("T", "b", [], tmp_path)
    assert r.success and r.details["publishStatus"] == "draft"


def test_disabled_in_settings(settings, tmp_path):
    settings["publishing"]["medium"]["enabled"] = False
    r = pub(settings, "tok", []).publish("T", "b", [], tmp_path)
    assert r.status == "unavailable" and "disabled" in r.reason

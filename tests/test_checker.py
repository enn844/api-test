import requests

from api_checker.checker import Result, check_one, lookup, run_all, substitute


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class FakeSession:
    """记录调用参数，返回预设响应或抛出预设异常。"""

    def __init__(self, response=None, exc=None):
        self.response = response
        self.exc = exc
        self.calls = []

    def request(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc is not None:
            raise self.exc
        return self.response


def _case(**overrides):
    base = {"name": "demo", "method": "GET", "url": "http://127.0.0.1/x", "expect_status": 200}
    base.update(overrides)
    return base


def test_passing_case():
    session = FakeSession(FakeResponse(200, {"ok": True}))
    result, _ = check_one(_case(), session=session)
    assert isinstance(result, Result)
    assert result.passed is True
    assert result.status_code == 200


def test_status_mismatch_fails():
    session = FakeSession(FakeResponse(500, {}))
    result, _ = check_one(_case(), session=session)
    assert result.passed is False
    assert "500" in result.error


def test_connection_error_returns_failed_result():
    session = FakeSession(exc=requests.ConnectionError("boom"))
    result, extracted = check_one(_case(), session=session)
    assert result.passed is False
    assert "boom" in result.error
    assert extracted == {}


def test_variable_substitution_in_url():
    session = FakeSession(FakeResponse(200, {}))
    check_one(_case(url="http://127.0.0.1/x?token=${token}"), session=session, variables={"token": "abc"})
    assert session.calls[0]["url"] == "http://127.0.0.1/x?token=abc"


def test_json_contains_assertion_passes_and_fails():
    ok_session = FakeSession(FakeResponse(200, {"code": 0}))
    result, _ = check_one(_case(expect_json_contains={"code": 0}), session=ok_session)
    assert result.passed is True

    bad_session = FakeSession(FakeResponse(200, {"code": 1}))
    result, _ = check_one(_case(expect_json_contains={"code": 0}), session=bad_session)
    assert result.passed is False
    assert "code" in result.error


def test_extract_variable():
    session = FakeSession(FakeResponse(200, {"data": {"token": "t-1"}}))
    result, extracted = check_one(_case(extract={"token": "$.data.token"}), session=session)
    assert result.passed is True
    assert extracted == {"token": "t-1"}


def test_run_all_passes_extracted_variable_to_next_case():
    class ChainSession:
        def __init__(self):
            self.calls = []
            self.count = 0

        def request(self, **kwargs):
            self.calls.append(kwargs)
            self.count += 1
            if self.count == 1:
                return FakeResponse(200, {"token": "chain-token"})
            return FakeResponse(200, {"ok": True})

    session = ChainSession()
    results = run_all(
        [
            _case(name="login", method="POST", extract={"token": "$.token"}),
            _case(name="profile", url="http://127.0.0.1/profile?t=${token}"),
        ],
        session=session,
    )
    assert [r.passed for r in results] == [True, True]
    assert session.calls[1]["url"] == "http://127.0.0.1/profile?t=chain-token"


def test_substitute_leaves_unknown_placeholder():
    assert substitute("${missing}", {}) == "${missing}"


def test_lookup_nested_and_missing():
    payload = {"a": {"b": [{"c": 1}]}}
    assert lookup(payload, "$.a.b[0].c") == 1
    assert lookup(payload, "$.a.b[5].c") is None
    assert lookup(payload, "$.absent.x") is None

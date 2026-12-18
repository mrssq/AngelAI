import json

import pytest

from angel import providers
from angel.catalog import Problem, Request
from angel.language import Dialogue, plan


def request(vendor, message):
    return plan(
        Request(text=message, provider=vendor, conversation="class"), Dialogue()
    )


@pytest.mark.parametrize("vendor", ["ollama", "gemini", "openai"])
def test_provider(vendor, monkeypatch):
    monkeypatch.setenv(vendor.upper() + "_API_KEY", "test-key")
    seen = []

    class Result:
        def raise_for_status(self):
            return self

        def json(self):
            text = '{"intent":"record"}'
            return {
                "message": {"content": text},
                "choices": [{"message": {"content": text}}],
                "candidates": [{"content": {"parts": [{"text": text}]}}],
            }

    def post(client, url, **kwargs):
        seen.append(url + json.dumps(kwargs["json"]))
        return Result()

    monkeypatch.setattr(providers.httpx.Client, "post", post)
    s = request(vendor, "Add A record privatehost 10.4.5.99 privateorg.test")
    assert s[-1].args["name"] == "privatehost"
    assert len(seen) == 1 and all(
        x not in seen[0] for x in ["privatehost", "privateorg", "10.4.5.99", "test-key"]
    )
    with pytest.raises(Problem, match="secret"):
        request(vendor, "Create user Lina password=123")
    assert len(seen) == 1


@pytest.mark.parametrize(
    "raw",
    [
        '{"intent":"role","script":"junk"}',
        "{}",
        '{"intent":"shell"}',
        "bad",
        '{"intent":"user"}',
    ],
)
def test_invalid_model(monkeypatch, raw):
    class Result:
        def raise_for_status(self):
            return self

        def json(self):
            return {"message": {"content": raw}}

    monkeypatch.setattr(providers.httpx.Client, "post", lambda *a, **k: Result())
    with pytest.raises(Problem):
        request("ollama", "Install IIS")


def test_missing_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(Problem, match="provider"):
        request("openai", "Install DNS")

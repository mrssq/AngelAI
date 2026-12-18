import pytest
from fastapi.testclient import TestClient

from angel.adapters import Simulator
from angel.api import create_app
from angel.catalog import Approval, Problem, Request
from angel.engine import Engine
from angel.language import Dialogue, plan


@pytest.fixture
def engine(tmp_path):
    p = tmp_path / "test.sqlite"
    return Engine(p, Simulator(p))


def preview(e, text="install IIS"):
    return e.preview(plan(Request(text=text, conversation="c"), Dialogue()), "local")


def run(e, p, confirmation="SIMULATE"):
    return e.approve(
        p["id"],
        Approval(approve=True, digest=p["digest"], confirmation=confirmation),
        False,
    )


def test_approval(engine):
    p = preview(engine)
    with pytest.raises(Problem, match="confirm"):
        run(engine, p, "")
    assert engine.adapter.facts()["roles"] == []
    assert run(engine, p)["status"] == "simulated"
    with pytest.raises(Problem):
        run(engine, p)
    assert run(engine, preview(engine))["events"][-2]["status"] == "skipped"


def test_block(engine):
    p = preview(engine, "Create user salem")
    assert p["error"] == "domain_required"
    with pytest.raises(Problem):
        run(engine, p)


def test_demo(engine):
    p = preview(
        engine,
        "Create forest acme.test and create OU Sales and create group SalesTeam and create user lina and add A record web 10.1.2.3",
    )
    assert run(engine, p)["status"] == "simulated"
    assert engine.adapter.facts()["domain"] == "acme.test"
    assert run(engine, preview(engine, "Create user iris"))["status"] == "simulated"


def test_verify(engine, monkeypatch):
    monkeypatch.setattr(engine.adapter, "apply", lambda s: False)
    p = run(engine, preview(engine))
    assert p["status"] == "failed" and p["error"] == "unverified"


def test_interrupt(engine):
    p = preview(engine)
    engine.save(p, "running")
    e = Engine(engine.path, engine.adapter)
    assert e.get(p["id"])["status"] == "interrupted"
    with pytest.raises(Problem):
        run(e, p)


def test_restart(engine, monkeypatch):
    monkeypatch.setattr(engine.adapter, "apply", lambda s: True)
    assert run(engine, preview(engine))["status"] == "restart_required"
    assert preview(engine)["error"] == "restart"


def test_collision(engine):
    p = preview(engine)
    preview(engine)
    with pytest.raises(Problem):
        run(engine, p)


def test_stale(engine):
    p = preview(engine)
    p["steps"][0]["args"]["role"] = "dns"
    engine.save(p, "preview")
    with pytest.raises(Problem):
        run(engine, p)


def test_api(engine):
    with TestClient(
        create_app(engine, "test", 8472), base_url="http://127.0.0.1:8472"
    ) as c:
        assert c.get("/api/state").status_code == 403
        c.headers.update({"authorization": "Bearer test"})
        assert (
            c.get("/api/state", headers={"origin": "https://example.org"}).status_code
            == 403
        )
        assert c.get("/api/state").json()["simulated"]
        bad = c.post("/api/plans", json={"secret": "abc123"})
        assert bad.status_code == 422 and "abc123" not in bad.text
        p = c.post(
            "/api/plans", json={"text": "check server", "conversation": "a"}
        ).json()
        url = "/api/plans/" + p["id"]
        assert (
            c.post(
                url + "/approve", json={"approve": False, "digest": p["digest"]}
            ).status_code
            == 422
        )
        assert (
            c.post(
                url + "/approve", json={"approve": True, "digest": p["digest"]}
            ).status_code
            == 200
        )
        assert '"simulated"' in c.get(url + "/events").text
        assert c.get(url).json()["status"] == "simulated"

import sqlite3

import pytest
from pydantic import ValidationError

from angel.adapters import Simulator
from angel.catalog import Approval, Problem, Request
from angel.engine import Engine
from angel.language import Dialogue, plan
from angel.migrations import upgrade
from angel.storage import connect


def ask(text, d=None):
    return plan(Request(text=text, conversation="release"), d or Dialogue())


def test_legacy_migration(tmp_path):
    path = tmp_path / "old.sqlite"
    with connect(path) as db:
        db.execute("create table plans(id text primary key,body text)")
        db.execute("insert into plans values('one','{}')")
    upgrade(path, True)
    upgrade(path, True)
    with connect(path) as db:
        assert db.execute("pragma user_version").fetchone() == (2,)
        assert db.execute("select * from plans").fetchall() == [("one", "{}")]
        assert db.execute("pragma quick_check").fetchone() == ("ok",)
        assert db.execute(
            "select count(*) from sqlite_master where type='table'"
        ).fetchone() == (3,)


def test_downgrade_blocked(tmp_path):
    path = tmp_path / "new.sqlite"
    with connect(path) as db:
        db.execute("pragma user_version=99")
    with pytest.raises(Problem, match="database_version"):
        upgrade(path, False)
    with connect(path) as db:
        assert db.execute("pragma user_version").fetchone() == (99,)


def test_migration_rollback(tmp_path):
    path = tmp_path / "invalid.sqlite"
    with connect(path) as db:
        db.execute("create table plans(id text)")
    with pytest.raises(sqlite3.OperationalError):
        upgrade(path, False)
    with connect(path) as db:
        assert db.execute("pragma user_version").fetchone() == (0,)
        assert db.execute(
            "select name from sqlite_master where type='table'"
        ).fetchall() == [("plans",)]


@pytest.mark.parametrize(
    "en,ar,kind",
    [
        ("Check IIS status", "افحص IIS", "iis_health"),
        (
            "Create lab certificate portal.test",
            "أنشئ شهادة مختبر portal.test",
            "lab_cert",
        ),
        (
            "Give group LabFinance read access to folder Finance",
            "امنح مجموعة LabFinance قراءة مجلد Finance",
            "folder_read",
        ),
    ],
)
def test_pairs(en, ar, kind):
    assert ask(en) == ask(ar)
    assert ask(en)[-1].kind == kind


def test_restricted_permissions():
    with pytest.raises(ValidationError):
        ask("Give group DomainAdmins read access to folder Finance")
    assert [
        s.kind for s in ask("Give group LabFinance read access to folder Finance")
    ] == ["role", "folder", "group", "folder_read"]


def test_same_department():
    d = Dialogue()
    ask("Create OU Sales", d)
    assert ask("Create user Amir in that OU", d)[-1].args["parent"] == "sales"
    assert ask("أنشئ مستخدم Lina في نفس القسم", d)[-1].args["parent"] == "sales"


def test_restart_barrier_and_boot_change(tmp_path, monkeypatch):
    path = tmp_path / "restart.sqlite"
    adapter = Simulator(path)
    engine = Engine(path, adapter)
    preview = engine.preview(ask("install IIS"), "local")
    monkeypatch.setattr(adapter, "apply", lambda s: True)
    assert (
        engine.approve(
            preview["id"],
            Approval(approve=True, confirmation="SIMULATE", digest=preview["digest"]),
            False,
        )["status"]
        == "restart_required"
    )
    e2 = Engine(path, Simulator(path))
    assert e2.facts()["restart"]
    initial = e2.adapter.facts
    monkeypatch.setattr(e2.adapter, "facts", lambda: {**initial(), "boot": "new"})
    assert not e2.facts()["restart"]


def test_role_and_access_replay(tmp_path):
    path = tmp_path / "permissions.sqlite"
    e = Engine(path, Simulator(path))
    text = (
        "Create forest school.test and give group LabStaff read access to folder Office"
    )
    for attempt in range(2):
        p = e.preview(ask(text), "local")
        result = e.approve(
            p["id"],
            Approval(approve=True, confirmation="SIMULATE", digest=p["digest"]),
            False,
        )
        assert result["status"] == "simulated"
        if attempt:
            assert not any(ev["status"] == "applying" for ev in result["events"])

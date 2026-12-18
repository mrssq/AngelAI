import pytest
from pydantic import ValidationError

from angel.catalog import Problem, Request, Step
from angel.language import Dialogue, plan


def ask(text, d=None):
    return plan(Request(text=text, conversation="demo"), d or Dialogue())


@pytest.mark.parametrize(
    "text,kinds",
    [
        ("Install IIS and install DNS and install IIS", ["role", "role"]),
        ("أنشئ وحدة تنظيمية باسم Sales ثم أنشئ مستخدم باسم lina", ["ou", "user"]),
        ("اعرض حالة الخادم", ["inventory"]),
        ("Check firewall profiles", ["firewall"]),
        ("Create group policy Baseline", ["role", "policy"]),
        ("ثبت دور DHCP", ["role"]),
        (
            "Create DNS zone lab.test and add A record app 10.1.1.5",
            ["role", "zone", "record"],
        ),
        ("Create DHCP scope Office 10.0.1.5 10.0.1.50", ["role", "scope"]),
        ("Check network adapters", ["network"]),
        ("Show backup status", ["backup_status"]),
        ("Create forest acme.test and create OU Sales", ["role", "forest", "ou"]),
    ],
)
def test_parse(text, kinds):
    assert [s.kind for s in ask(text)] == kinds


def test_follow_up():
    d = Dialogue()
    assert ask("create DNS zone", d)["missing"] == ["domain"]
    assert ask("lab.test", d)[-1].args["domain"] == "lab.test"
    assert ask("add A record app 10.1.2.3", d)[-1].args["domain"] == "lab.test"


@pytest.mark.parametrize(
    "text",
    [
        "Delete user bob",
        "do not install DNS",
        "أنشئ مستخدم باسم admin",
        "create user bob; echo x",
        "install iis password=abc",
        "كلمة المرور abc",
        "create user a$bad",
        "create group ../abc",
        "create user administrator",
        "add A record web 8.8.8.8 lab.test",
        "install ftp",
        "create scope Foo 10.0.0.8 10.0.0.2",
    ],
)
def test_reject(text):
    with pytest.raises((Problem, ValidationError)):
        ask(text)


def test_nested():
    for msg in [
        "Create user Lina in OU Finance",
        "أنشئ مستخدم Lina في وحدة تنظيمية Finance",
    ]:
        steps = ask(msg)
        assert [s.kind for s in steps] == ["ou", "user"]
        assert steps[-1].args == {"name": "lina", "parent": "finance"}


def test_extra():
    with pytest.raises(ValidationError):
        Step(kind="role", args={"role": "dns", "command": "foo"})

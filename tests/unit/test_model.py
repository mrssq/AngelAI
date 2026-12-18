import pytest

from angel.catalog import Problem, Request
from angel.language import Dialogue, plan


@pytest.mark.parametrize(
    "message,kind",
    [
        ("Is my antivirus running?", "security"),
        ("هل الاتصال يعمل؟", "network"),
        ("Show me machine details", "inventory"),
        ("Check TLS expiry", "certificates"),
        (
            "Our company needs a forest named atlas.test, an OU Finance and a user named Lina",
            "user",
        ),
        ("Install IIS and DNS", "role"),
        ("أنشئ غابة atlas.test ثم وحدة تنظيمية Finance", "ou"),
    ],
)
def test_paraphrase(message, kind):
    steps = plan(Request(text=message, conversation="c"), Dialogue())
    assert steps[-1].kind == kind


@pytest.mark.parametrize(
    "message", ["write a novel", "مرحبا", "run arbitrary code", "show me magic"]
)
def test_unknown(message):
    with pytest.raises(Problem):
        plan(Request(text=message, conversation="c"), Dialogue())

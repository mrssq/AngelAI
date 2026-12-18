"""Keep documentation executable against a clean, temporary simulation."""

import re
from pathlib import Path

from angel.adapters import Simulator
from angel.catalog import Approval, Request
from angel.engine import Engine
from angel.language import Dialogue, plan

DOCS = Path(__file__).resolve().parents[2] / "docs"


def ask(message):
    return plan(Request(text=message, conversation="rehearsal"), Dialogue())


def test_rehearsal(tmp_path):
    path = tmp_path / "demo.sqlite"
    engine = Engine(path, Simulator(path))
    prompts = re.findall("“([^”]+)”", (DOCS / "DEMO.md").read_text(encoding="utf8"))
    assert len(prompts) == 7
    for message in prompts:
        p = engine.preview(ask(message), "local")
        final = engine.approve(
            p["id"],
            Approval(approve=True, digest=p["digest"], confirmation="SIMULATE"),
            False,
        )
        assert final["status"] == "simulated"
    assert len(engine.history()) == 7
    path.rename(tmp_path / "closed.sqlite")


def test_user_manual():
    count = 0
    for row in (DOCS / "MANUAL.md").read_text(encoding="utf8").splitlines():
        if not row.startswith("| ") or row.startswith("| English"):
            continue
        en, ar = row.split("|")[1:3]
        assert ask(en) == ask(ar)
        count += 1
    assert count == 17

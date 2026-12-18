"""Folder actions still require an explicit verb and agreement with the parser."""

import pytest

from angel.catalog import Problem, Request
from angel.language import Dialogue, plan


def preview(message):
    return plan(
        Request(text=message, provider="offline", conversation="folders"), Dialogue()
    )


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Create folder AngelProof", "angelproof"),
        ("أنشئ مجلد LabNotes", "labnotes"),
        ("Create a folder named Docs", "docs"),
    ],
)
def test_explicit_creation(monkeypatch, text, expected):
    monkeypatch.setattr("angel.offline.runtime.infer", lambda clause: "folder")
    result = preview(text)
    assert [(x.kind, x.args) for x in result] == [
        ("role", {"role": "files"}),
        ("folder", {"name": expected}),
    ]


@pytest.mark.parametrize("text", ["Show folder permissions", "افحص صلاحيات المجلد"])
def test_inspection_cannot_create(monkeypatch, text):
    monkeypatch.setattr("angel.offline.runtime.infer", lambda clause: "permissions")
    assert [x.kind for x in preview(text)] == ["permissions"]
    monkeypatch.setattr("angel.offline.runtime.infer", lambda clause: "folder")
    with pytest.raises(Problem, match="model_disagreement"):
        preview(text)


@pytest.mark.parametrize("answer", ["permissions", "role", "unknown"])
def test_no_implicit_fallback(monkeypatch, answer):
    monkeypatch.setattr("angel.offline.runtime.infer", lambda clause: answer)
    with pytest.raises(Problem, match="model_disagreement|ambiguous"):
        preview("Create folder AngelProof")

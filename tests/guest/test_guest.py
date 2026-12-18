"""Opt-in read-only integration. There is no batch approval switch."""

import os
from pathlib import Path

import pytest

from angel.adapters import Enrollment, Guest


@pytest.mark.skipif(
    not os.getenv("ANGEL_AUTHORIZED_READ_TEST"),
    reason="Obtain lab approval and specify enrollment inside guest",
)
def test_enrolled_identity():
    e = Enrollment.model_validate_json(
        Path(os.environ["ANGEL_AUTHORIZED_READ_TEST"]).read_bytes()
    )
    facts = Guest(e).facts()
    assert facts["server"] == e.computer and facts["build"] == "26100"

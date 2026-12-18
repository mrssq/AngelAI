import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from tools import demo_entry


@pytest.mark.parametrize(
    "args",
    [["--guest", "dummy"], ["--enroll"], ["--en"], ["--ui-test", "--guest", "x"]],
)
def test_demo_rejects_guest_arguments(monkeypatch, args):
    monkeypatch.setattr(sys, "argv", ["demo"] + args)
    with (
        patch("sys.getwindowsversion", return_value=SimpleNamespace(product_type=1)),
        patch("launch.main") as start,
        pytest.raises(SystemExit),
    ):
        demo_entry.main()
    start.assert_not_called()


@pytest.mark.parametrize("product", [2, 3])
def test_demo_rejects_server(monkeypatch, product):
    monkeypatch.setattr(sys, "argv", ["demo"])
    with (
        patch(
            "sys.getwindowsversion", return_value=SimpleNamespace(product_type=product)
        ),
        patch("launch.main") as start,
        pytest.raises(SystemExit),
    ):
        demo_entry.main()
    start.assert_not_called()

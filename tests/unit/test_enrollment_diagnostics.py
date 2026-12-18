import json
import socket
import subprocess
from unittest.mock import patch

import pytest

from angel.adapters import SCRIPT, Enrollment, Guest
from angel.desktop import confirm_lab
from angel.enrollment import STAGES, Refusal, report, reserve, worker_failure


@pytest.fixture(autouse=True)
def isolate_machine_key():
    with patch("angel.adapters.ensure_enrolled"):
        yield


def target():
    return Enrollment(
        uuid="test-installation",
        computer="LAB-SERVER",
        authorized=True,
        snapshot="Synthetic-Checkpoint",
    )


@pytest.mark.parametrize(
    "stage",
    [
        "identity.binding",
        "identity.name",
        "identity.build",
        "identity.product",
        "identity.admin",
        "network.query",
        "domain.scope",
        "cim.os",
        "cim.system",
        "inventory.features",
        "inventory.domain",
        "inventory.zones",
        "inventory.boot",
        "inventory.json",
    ],
)
def test_guest_error_remains_a_refusal(stage, tmp_path, monkeypatch):
    assert stage in SCRIPT.read_text()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    stderr = f"PRIVATE-TEXT\nANGEL_STAGE|{stage}|24|denied\r\n".encode()
    with patch(
        "subprocess.run", return_value=subprocess.CompletedProcess([], 3, b"", stderr)
    ) as run:
        with pytest.raises(Refusal) as exc:
            Guest(target())
        assert run.call_count == 1
        cmd = run.call_args.args[0]
        assert "-File" in cmd and "-ExecutionPolicy" not in cmd
        assert json.loads(bytes.fromhex(cmd[-1]))["mode"] == "inspect"
    assert exc.value.stage == stage
    assert exc.value.code == "enrollment"
    message = report(exc.value)
    text = (tmp_path / "AngelAI" / "enrollment.jsonl").read_text()
    assert json.loads(text)["stage"] == stage
    assert json.loads(text)["result"] == "refused"
    assert "PRIVATE-TEXT" not in message + text
    assert "LAB-SERVER" not in message + text
    assert "Synthetic-Checkpoint" not in message + text


def test_policy_before_worker():
    e = worker_failure(
        subprocess.CompletedProcess([], 1, b"", b"PSSecurityException: redacted")
    )
    assert e.stage == "worker.policy"


def test_timeout():
    with (
        patch("subprocess.run", side_effect=subprocess.TimeoutExpired("worker", 90)),
        pytest.raises(Refusal) as e,
    ):
        Guest(target())
    assert e.value.stage == "worker.timeout"


def test_slow_inventory_reports_only_known_phase(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    error = subprocess.TimeoutExpired(
        "worker",
        600,
        stderr=b"ANGEL_PROGRESS|cim.os\r\nANGEL_PROGRESS|inventory.features\r\nANGEL_PROGRESS|secret\r\nPRIVATE-TEXT",
    )
    with patch("subprocess.run", side_effect=error) as run, pytest.raises(Refusal) as e:
        Guest(target())
    assert run.call_args.kwargs["timeout"] == 600
    assert e.value.stage == "worker.timeout"
    msg = report(e.value)
    assert (
        "phase = inventory.features" in msg
        and "secret" not in msg
        and "PRIVATE" not in msg
    )


def test_bad_output():
    for data in (b"garbage", b"{}", b'{"operator":"someone"}'):
        with (
            patch(
                "subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, data, b""),
            ),
            pytest.raises(Refusal) as e,
        ):
            Guest(target())
        assert e.value.stage == "worker.response"


def test_matching_inventory_contract():
    facts = {
        "operator": "lab",
        "server": "LAB-SERVER",
        "build": "26100",
        "roles": [],
        "zones": [],
        "domain": None,
        "boot": "12345",
        "restart": False,
    }
    with patch(
        "subprocess.run",
        return_value=subprocess.CompletedProcess(
            [], 0, json.dumps(facts).encode(), b""
        ),
    ):
        assert Guest(target()).actor == "lab"
    for field, value in [("server", "OTHER"), ("build", "19045")]:
        other = dict(facts, **{field: value})
        with (
            patch(
                "subprocess.run",
                return_value=subprocess.CompletedProcess(
                    [], 0, json.dumps(other).encode(), b""
                ),
            ),
            pytest.raises(Refusal),
        ):
            Guest(target())


def test_port_conflict_not_misreported():
    with socket.socket() as first, socket.socket() as second:
        reserve(first, 0)
        with pytest.raises(Refusal) as e:
            reserve(second, first.getsockname()[1])
    assert e.value.stage in {"listener.busy", "listener.denied"}


def test_error_text_is_not_a_stage():
    err = worker_failure(
        subprocess.CompletedProcess(
            [], 6, b"", b"ANGEL_STAGE|enrollment.ready|12|denied"
        )
    )
    assert err.stage == "worker.legacy"
    assert "enrollment.ready" in STAGES


def test_enrollment_denial_does_not_write(monkeypatch):
    from types import SimpleNamespace

    with (
        patch("angel.desktop.ctypes.windll.shell32.IsUserAnAdmin", return_value=True),
        patch(
            "sys.getwindowsversion",
            return_value=SimpleNamespace(product_type=3, build=26100),
        ),
        patch("angel.desktop.local_id", return_value="local-id"),
        patch("winreg.OpenKey", side_effect=FileNotFoundError),
        patch("winreg.CreateKeyEx") as write,
        patch("angel.desktop.ctypes.windll.user32.MessageBoxW", return_value=7),
        pytest.raises(SystemExit),
    ):
        confirm_lab()
    write.assert_not_called()


def test_no_administrator_stops_before_dialog():
    with (
        patch("angel.desktop.ctypes.windll.shell32.IsUserAnAdmin", return_value=False),
        patch("angel.desktop.ctypes.windll.user32.MessageBoxW") as dialog,
        pytest.raises(Refusal) as failure,
    ):
        confirm_lab()
    assert failure.value.stage == "identity.admin"
    dialog.assert_not_called()

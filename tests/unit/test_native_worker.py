import hashlib
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

import launch
from angel.adapters import SCRIPT
from angel.enrollment import Refusal, worker_failure
from angel.windows_worker import child_environment, diagnostic, verify_worker
from angel.worker_hash import DIGEST


def test_packaged_script_matches_reviewed_bytes():
    assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest() == DIGEST


def test_tampered_worker_refused(monkeypatch, tmp_path):
    script = tmp_path / "Guest.ps1"
    script.write_text("# edited")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    with pytest.raises(Refusal) as e:
        verify_worker(script)
    assert e.value.stage == "worker.integrity"


def test_profile_does_not_drop_windows_policy(monkeypatch):
    monkeypatch.setenv("PSExecutionPolicyPreference", "AllSigned")
    monkeypatch.setenv("OPENAI_API_KEY", "never-forward")
    monkeypatch.setenv("PATH", "untrusted-search-path")
    env = {k.upper(): v for k, v in child_environment().items()}
    assert env["PSEXECUTIONPOLICYPREFERENCE"] == "AllSigned"
    assert "OPENAI_API_KEY" not in env
    assert "untrusted-search-path" not in env["PATH"]
    assert env["COMSPEC"].endswith("System32\\cmd.exe")
    assert "Wbem" in env["PATH"]


@pytest.mark.parametrize(
    "text,stage",
    [
        ("running scripts is disabled on this system", "worker.restricted"),
        ("File X is not digitally signed", "worker.unsigned"),
        ("CategoryInfo : SecurityError: (:) []", "worker.policy"),
        ("FullyQualifiedErrorId : UnauthorizedAccess", "worker.access"),
        ("ParameterBindingValidationException", "worker.argument"),
        ("UnexpectedToken", "worker.parse"),
        ("CouldNotAutoloadMatchingModule", "worker.module"),
        ("", "worker.exit"),
    ],
)
def test_failure_uses_both_ps_channels(text, stage):
    for b in (text.encode(), text.encode("utf-16-le")):
        assert worker_failure(subprocess.CompletedProcess([], 1, b, b"")).stage == stage
        assert worker_failure(subprocess.CompletedProcess([], 1, b"", b)).stage == stage


def test_localized_windows_security_failure():
    err = b"CategoryInfo : SecurityError: (:) []\r\n  + FullyQualifiedErrorId : UnauthorizedAccess\r\n"
    with patch("angel.windows_worker.read_policy", return_value="Restricted"):
        result = diagnostic(
            subprocess.CompletedProcess([], 1, b"", err), Path("PowerShell.exe"), SCRIPT
        )
    assert result.category == "SecurityError"
    assert result.error_id == "UnauthorizedAccess"
    assert result.stage == "worker.restricted"
    assert result.phase == "before-script-marker"


def test_worker_policy_read_is_read_only():
    with patch(
        "angel.windows_worker.native_run",
        return_value=subprocess.CompletedProcess([], 0, b"RemoteSigned\r\n", b""),
    ) as run:
        result = diagnostic(
            subprocess.CompletedProcess([], 1, b"", b""), Path("powershell.exe"), SCRIPT
        )
    assert result.policy == "RemoteSigned"
    assert run.call_args.args[0][-2:] == ["-Command", "Get-ExecutionPolicy"]


@pytest.mark.parametrize("product,expected", [(1, False), (2, True), (3, True)])
def test_native_server_startup(product, expected, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    with patch("sys.getwindowsversion") as ver:
        ver.return_value.product_type = product
        assert launch.server_launch() is expected

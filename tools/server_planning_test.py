"""Run on Windows client only. Use a packaged Application directory. Never approve."""

import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

if (
    __name__ != "__main__"
    or sys.platform != "win32"
    or sys.getwindowsversion().product_type != 1
    or not __debug__
):
    raise SystemExit(
        "Run with a Windows client Python interpreter and assertions enabled"
    )
base = Path(sys.argv[1]).resolve(strict=True)
results = Path(sys.argv[2]).resolve()
results.mkdir(parents=True, exist_ok=True)
temp = Path(tempfile.mkdtemp(dir=results))
receipt = {"mode": "Offline planning only, no approvals or administration", "cases": []}
fresh = temp / "clean-profile"
fresh.mkdir()
env = {
    k: v
    for k, v in os.environ.items()
    if k.upper()
    in {
        "WINDIR",
        "SYSTEMROOT",
        "USERPROFILE",
        "SYSTEMDRIVE",
        "COMPUTERNAME",
        "PUBLIC",
        "PROGRAMFILES",
        "PROGRAMDATA",
        "APPDATA",
        "USERNAME",
        "COMMONPROGRAMFILES",
    }
}
session = secrets.token_hex(32)
env.update(
    LOCALAPPDATA=str(fresh),
    TMP=str(fresh),
    TEMP=str(fresh),
    PATH=os.environ["SystemRoot"] + r"\System32;" + os.environ["SystemRoot"],
    ANGEL_TEST_SESSION=session,
)


def call(route, data=None):
    req = urllib.request.Request(
        "http://127.0.0.1:8473/api/" + route,
        headers={
            "Authorization": "Bearer " + session,
            "Content-Type": "application/json",
        },
        data=None if data is None else json.dumps(data).encode(),
    )
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            req, timeout=360
        ) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        obj = json.loads(e.read())
        print(
            "API failure",
            e.code,
            obj.get("code"),
            round(time.monotonic() - t, 2),
            flush=True,
        )
        raise


exe = base / "Server Files/AngelAI.exe"
t = time.monotonic()
p = subprocess.Popen(
    [str(exe), "--ui-test", "--no-browser"],
    env=env,
    cwd=fresh,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
try:
    for i in range(100):
        assert p.poll() is None, p.returncode
        try:
            state = call("state")
            break
        except OSError:
            time.sleep(0.3)
    else:
        raise RuntimeError("startup")
    assert (
        state["simulated"]
        and not state["history"]
        and state["defaultProvider"] == "offline"
    )
    receipt["readySeconds"] = round(time.monotonic() - t, 3)

    for msg, expected in [
        ("Show server inventory", ["inventory"]),
        ("اعرض حالة الخادم", ["inventory"]),
        ("Install DNS and install IIS", ["role", "role"]),
        ("Create DNS zone school.test", ["role", "zone"]),
        ("أضف سجل portal 10.40.3.9", ["role", "record"]),
        ("افحص خادم الويب", ["iis_health"]),
        ("Check network adapters", ["network"]),
        ("Create folder AngelProof", ["role", "folder"]),
        (
            "Show server inventory and create folder AngelReview",
            ["role", "inventory", "folder"],
        ),
        ("أنشئ مجلد LabNotes", ["role", "folder"]),
        ("Show folder permissions", ["permissions"]),
        ("افحص صلاحيات المجلد", ["permissions"]),
    ]:
        t = time.monotonic()
        plan = call(
            "plans", dict(text=msg, provider="offline", conversation="transfer")
        )
        status = "blocked" if expected[-1] == "record" else "preview"
        assert (
            plan["simulated"]
            and plan["status"] == status
            and plan["provider"] == "offline"
        )
        steps = [x["kind"] for x in plan["steps"]]
        if steps[-1] == "folder":
            assert plan["steps"][0]["args"] == {"role": "files"}
            assert plan["steps"][-1]["args"] == {"name": msg.split()[-1].lower()}
        assert steps == expected and (
            steps[-1] != "record"
            or plan["steps"][-1]["args"]["domain"] == "school.test"
        )
        if status == "preview":
            call("plans/" + plan["id"] + "/cancel", {})
            assert call("plans/" + plan["id"])["status"] == "cancelled"
        else:
            assert plan["error"] == "zone_required"
        receipt["cases"].append(
            dict(
                text=msg,
                steps=steps,
                status=status,
                error=plan.get("error"),
                seconds=round(time.monotonic() - t, 3),
            )
        )
        print(receipt["cases"][-1], flush=True)
    for conversation,brief in [("encompany","Configure a Windows Server 2025 infrastructure for a company with 30 employees divided into IT, HR, and Accounting departments. Create an Active Directory domain named acme.test, organize the departments, configure DNS and DHCP, create employee accounts and groups, configure appropriate Group Policies, and prepare department file shares."),("arcompany","جهز بنية تحتية لشركة فيها 30 موظف موزعين على أقسام تقنية المعلومات والموارد البشرية والمحاسبة. أنشئ مجال acme.test مع DNS وDHCP ومجموعات وحسابات وسياسات مجموعة ومشاركة ملفات للأقسام.")]:
        start=time.monotonic()
        def request(text, conversation=conversation):
            return call("plans",dict(text=text,provider="offline",conversation=conversation))
        reply=request(brief)
        assert reply["missing"]==["dhcp_range"] and reply["outline"]["employees"]==30
        proposal=request("10.42.0.100 10.42.0.149")
        assert proposal["simulated"] and proposal["status"]=="preview"
        actions=proposal["steps"]
        assert len(actions)==27
        assert [s["args"]["parent"] for s in actions if s["kind"]=="roster"]==["it","hr","accounting"]
        assert sum(int(s["args"]["count"]) for s in actions if s["kind"]=="roster")==30
        assert sum(s["kind"]=="share" for s in actions)==3
        assert sum(s["kind"]=="baseline" for s in actions)==1
        assert actions[-1]["kind"]=="scope" and actions[-1]["args"]["domain"]=="acme.test"
        assert actions[-2]["args"]["departments"]=="it,hr,accounting"
        call("plans/"+proposal["id"]+"/cancel",{})
        follow=request("Add A record portal 10.42.0.10")
        assert follow["status"]=="blocked" and follow["error"]=="zone_required"
        assert follow["steps"][-1]["args"]["domain"]=="acme.test"
        receipt[conversation]=dict(text=brief,missing=reply,plan=actions,followup=follow["error"],seconds=round(time.monotonic()-start,3))
        print(conversation,len(actions),"steps with cancelled preview and blocked follow-up",flush=True)
finally:
    if p.poll() is None:
        subprocess.run(
            [
                str(Path(os.environ["SYSTEMROOT"]) / "System32/taskkill.exe"),
                "/PID",
                str(p.pid),
                "/T",
                "/F",
            ],
            stdout=subprocess.DEVNULL, check=False,
        )
    p.wait(timeout=15)

(results / "packaged-planning.json").write_text(
    json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf8"
)

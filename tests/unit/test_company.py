from unittest.mock import patch
from types import SimpleNamespace
import pytest
from angel.adapters import Simulator, local_binding, ensure_enrolled, Enrollment, SCRIPT
from angel.desktop import confirm_lab
from angel.catalog import Approval, Request, Step, Problem
from angel.language import Dialogue, plan, order
from angel.engine import Engine

BRIEF="Configure a Windows Server 2025 infrastructure for a company with 30 employees divided into IT, HR, and Accounting departments. Create an Active Directory domain named acme.test, organize the departments, configure DNS and DHCP, create employee accounts and groups, configure appropriate Group Policies, and prepare department file shares."
ARABIC="جهز بنية تحتية لشركة فيها 30 موظف موزعين على أقسام تقنية المعلومات والموارد البشرية والمحاسبة. أنشئ مجال acme.test مع DNS وDHCP ومجموعات وحسابات وسياسات مجموعة ومشاركة ملفات للأقسام."
RANGE="10.42.0.100 10.42.0.149"

def ask(text,d,provider="local"):
    return plan(Request(text=text,provider=provider,conversation="company"),d)

@pytest.mark.parametrize("msg",[BRIEF,ARABIC])
def test_bilingual_company(msg,tmp_path):
    d=Dialogue()
    reply=ask(msg,d)
    assert reply["missing"]==["dhcp_range"]
    assert reply["outline"]["departments"]==["it","hr","accounting"]
    steps=ask(RANGE,d)
    assert len(steps)==27
    assert steps==order(steps)
    kinds=[s.kind for s in steps]
    assert kinds.count("roster")==3 and kinds.count("share")==3 and kinds.count("ou")==3
    assert sum(int(s.args["count"]) for s in steps if s.kind=="roster")==30
    for a,b in [("forest","ou"),("role","forest"),("group","roster"),("folder_read","share")]:
        assert kinds.index(a)<kinds.index(b)
    assert ask("Add A record portal 10.42.0.10",d)[-1].args["domain"]=="acme.test"
    path=tmp_path/"test.sqlite"
    engine=Engine(path,Simulator(path))
    preview=engine.preview(steps,"local")
    assert preview["status"]=="preview"
    result=engine.approve(preview["id"],Approval(approve=True,digest=preview["digest"],confirmation="SIMULATE"),False)
    assert result["status"]=="simulated"
    assert engine.preview(steps,"local")["status"]=="preview"

def test_scope_does_not_accept_unsafe_range():
    d=Dialogue()
    ask(BRIEF,d)
    with pytest.raises(ValueError):
        ask("10.1.2.3 10.1.3.4",d)
    assert len(ask(RANGE,d))==27

def test_missing_steps_and_uneven_split():
    d=Dialogue()
    assert ask(BRIEF.replace("30","31").replace("acme.test",""),d)["missing"]==["domain"]
    assert ask("acme.test",d)["missing"]==["dhcp_range"]
    assert [s.args["count"] for s in ask(RANGE,d) if s.kind=="roster"]==["11","10","10"]

@pytest.mark.parametrize("text",[BRIEF+" do not create accounts",BRIEF+" without users",BRIEF+" delete previous groups"])
def test_refuse_negative(text):
    with pytest.raises(Problem): ask(text,Dialogue())

def test_offline_disagreement_stops():
    with patch("angel.offline.runtime.infer",return_value="inventory"),pytest.raises(Problem,match="model_disagreement"):
        ask(BRIEF,Dialogue(),"offline")

@pytest.mark.parametrize("count",["-1","0","01","101","1;ls"])
def test_roster_bounds(count):
    with pytest.raises(ValueError):
        Step(kind="roster",args=dict(parent="it",group="labit",count=count))

def test_share_not_arbitrary():
    with pytest.raises(ValueError):
        Step(kind="share",args=dict(name="hr",group="labit"))

def test_binding_and_returning_admin(monkeypatch):
    monkeypatch.setenv("COMPUTERNAME","SERVER01")
    binding=local_binding("test-id","SERVER01")
    with (patch("angel.desktop.ctypes.windll.shell32.IsUserAnAdmin",return_value=True),
          patch("sys.getwindowsversion",return_value=SimpleNamespace(product_type=3,build=26100)),
          patch("angel.desktop.local_id",return_value="test-id"),
          patch("winreg.OpenKey"),patch("winreg.QueryValueEx",return_value=(binding,1)),
          patch("angel.desktop.ctypes.windll.user32.MessageBoxW") as dialog):
        record=confirm_lab()
        assert record.snapshot is None
        dialog.assert_not_called()
        with patch("angel.adapters.local_id",return_value="test-id"):
            ensure_enrolled(record)
            with pytest.raises(Problem):
                ensure_enrolled(Enrollment(uuid="test-id",computer="OTHER",authorized=True))

def test_worker_checks_real_os_without_hypervisor_gate():
    script=SCRIPT.read_text()
    assert all(x in script for x in ["identity.admin","identity.binding","identity.build","identity.product","identity.name","Manual","Preferred","-State InActive"])
    assert all(x not in script for x in ["VMware","network.active","-ExecutionPolicy","Set-ExecutionPolicy"])


def test_general_company_followups_and_activation():
    d = Dialogue()
    reply = ask("Set up a company with 30 employees across IT, HR & Accounting", d)
    assert reply["missing"] == ["domain"]
    assert ask("acme.test", d)["missing"] == ["dhcp_range"]
    steps = ask(RANGE, d)
    assert len(steps) == 27 and steps == order(steps)
    assert [s.args["count"] for s in steps if s.kind == "roster"] == ["10"] * 3
    assert steps[-2].args["departments"] == "it,hr,accounting"
    assert steps[-1].args["domain"] == "acme.test"
    assert "domain" not in ask("Create DHCP scope Office " + RANGE, Dialogue())[-1].args


def test_active_scope_checks_target():
    from angel.engine import prereq
    d = Dialogue()
    ask(BRIEF, d)
    step = ask(RANGE, d)[-1]
    f = dict(restart=False, roles=["dhcp"], domain=None, staticIPv4=["10.42.0.10"])
    assert prereq(step, f) == "domain_required"
    f["domain"] = "ACME.TEST"
    assert prereq(step, f) is None
    for address in ["10.42.0.120", "10.42.1.10"]:
        assert prereq(step, dict(f, staticIPv4=[address])) == "prerequisite"


def test_compound_sentences_and_shared_verbs():
    steps = ask("Install DNS, DHCP and IIS. Create folder Reports.", Dialogue())
    assert {s.args["role"] for s in steps if s.kind=="role"} == {"dns","dhcp","iis","files"}
    assert steps[-1].args["name"] == "reports"


def test_grounded_qwen_departments():
    text = "Deploy a company with 30 employees. Teams: Finance, IT and HR."
    for units, expected in [(["finance", "it", "hr"], ["finance", "it", "hr"]), (["sales"], [])]:
        with patch("angel.offline.runtime.infer",return_value={"intent":"company","departments":units}):
            reply = ask(text, Dialogue(), "offline")
            assert reply["outline"]["departments"] == expected

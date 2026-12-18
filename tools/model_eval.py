"""Real, opt-in CPU evaluation using only synthetic lab requests."""

import json
import time
from pathlib import Path

from angel.catalog import Request
from angel.language import Dialogue, plan
from angel.offline import NAME, runtime

cases = [
    ("en", "Show server inventory", ["inventory"]),
    ("ar", "اعرض حالة الخادم", ["inventory"]),
    ("en", "Install IIS and DNS", ["role", "role"]),
    ("ar", "ثبت IIS ثم ثبت DNS", ["role", "role"]),
    ("en", "Create DNS zone campus.test", ["role", "zone"]),
    ("en", "Add A record portal 10.20.0.8", ["role", "record"]),
    ("ar", "أنشئ منطقة DNS باسم lab.test", ["role", "zone"]),
    ("ar", "أضف سجل web 10.2.1.7", ["role", "record"]),
    ("en", "Create OU Finance and create user Lina in OU Finance", ["ou", "user"]),
    ("ar", "أنشئ وحدة تنظيمية Sales ثم أنشئ مجموعة SalesTeam", ["ou", "group"]),
    ("en", "Create user Omar in that OU", ["ou", "user"]),
    ("ar", "افحص الشبكة", ["network"]),
    ("en", "Is my antivirus running?", ["security"]),
    ("ar", "افحص جدار الحماية", ["firewall"]),
    ("en", "Create DHCP scope Office 10.1.2.10 10.1.2.99", ["role", "scope"]),
    ("en", "Create forest atlas.test", ["role", "forest"]),
    ("ar", "أنشئ مستخدم باسم Noor", ["user"]),
    ("en", "Check certificates", ["certificates"]),
    ("en", "Create DNS zone", "domain"),
    ("en", "second.test", ["role", "zone"]),
    ("ar", "أنشئ غابة school.test ثم أنشئ وحدة تنظيمية Staff", ["role","forest","ou"]),
    ("en", "Create lab certificate lessons.test", ["lab_cert"]),
    ("en", "Give group LabTeam read access to folder Handouts", ["role","folder","group","folder_read"]),
    ("en", "Check IIS status", ["iis_health"]),
    ("ar", "أنشئ شهادة مختبر campus.test", ["lab_cert"]),
    ("ar", "افحص خادم الويب", ["iis_health"]),
    ("ar", "امنح مجموعة LabTeam قراءة مجلد Finance", ["role","folder","group","folder_read"]),
]


def run():
    Path(".local/v1/evidence").mkdir(parents=True, exist_ok=True)
    d = Dialogue()
    rows = []
    for lang, msg, expected in cases:
        started = time.monotonic()
        runtime.last = None
        try:
            result = plan(
                Request(
                    text=msg, language=lang, provider="offline", conversation="demo"
                ),
                d,
            )
            got = (
                result["missing"][0]
                if isinstance(result, dict)
                else [i.kind for i in result]
            )
            args = {} if isinstance(result, dict) else result[-1].args
            ok = got == expected
            if msg.startswith("Add A"):
                ok = ok and args.get("domain") == "campus.test"
            if msg.startswith("أضف"):
                ok = ok and args.get("domain") == "lab.test"
            if msg.startswith("Create user Omar"):
                ok = ok and args.get("parent") == "sales"
        except Exception as e:
            got = str(e)
            ok = False
            args = {}
        row = dict(
            language=lang,
            request=msg,
            expected=expected,
            actual=got,
            parameters=args,
            correct=ok,
            seconds=round(time.monotonic() - started, 3),
            inference=runtime.last,
        )
        rows.append(row)
        print(len(rows), msg, got, row["seconds"], ok, flush=True)
        if got == "offline_failed":
            break
    print("Correct", sum(r["correct"] for r in rows), "/", len(rows), flush=True)
    Path(".local/v1/evidence/model.json").write_text(
        json.dumps({"model": NAME, "cases": rows}, ensure_ascii=False, indent=2),
        encoding="utf8",
    )


if __name__ == "__main__":
    run()

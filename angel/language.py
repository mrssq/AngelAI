"""Bilingual intent recognition with local slot filling and scoped dialogue."""

import re
from dataclasses import dataclass, field

from . import classifier, offline, providers
from .catalog import DEPENDS, DOMAIN, FIELDS, Problem, Request, Step
from .catalog import READ as READ_TASKS

SECRET = r"pass(?:word|wd|phrase)|secret|token|api[ _-]?key|private key|bearer|credential|كلم[ةه] (?:ال)?(?:مرور|سر)|رمز الدخول|sk-|AIza"
UNSAFE = r"\b(?:not|never|remove|drop|delete|disable|stop|uninstall|restart|reboot|reset|destroy|execute|powershell|cmd|script|grant|deny|allow|open|change|edit|modify|rename|enable user)\b|احذف|حذف|تعطيل|عطل|إزالة|ازالة|لا |تغيير|تعديل|افتح"
INTENTS = {
    "record": r"(?:dns )?(?:a record|host record|dns record)|سجل",
    "scope": r"(?:dhcp )?(?:scope|pool)|نطاق (?:dhcp|عناوين)",
    "zone": r"(?:dns )?zone|منطقة",
    "forest": r"(?:ad )?(?:forest|domain(?! (?:controller|services)))|غابة|دومين|مجال",
    "ou": r"organizational unit|department|ou|وحدة تنظيمية|قسم",
    "group": r"(?:security )?group|مجموعة",
    "policy": r"group policy|gpo|سياسة مجموعة|نهج مجموعة",
    "user": r"(?:ad )?(?:user|account)|مستخدم|حساب|موظف",
    "folder": r"folder|directory folder|مجلد",
    "firewall": r"firewall|جدار الحماية",
    "permissions": r"permissions|acl|أذونات|اذونات|صلاحيات",
    "certificates": r"certificates?|pki|الشهادات|شهادات",
    "backup_status": r"backup|نسخ احتياطي|النسخ الاحتياطي",
    "network": r"network(?:ing)?|adapters?|connectivity|interfaces?|الشبكة|شبكة",
    "security": r"security|defender|الأمان|الامان|الحماية",
    "directory": r"active directory|الدليل النشط",
    "inventory": r"server|inventory|roles|features|health|system|الخادم|السيرفر|الأدوار|الادوار|النظام",
}
ROLES = {
    "iis": r"iis|web server|خادم ويب|خادم الويب",
    "ad": r"ad ds|ad-domain-services|active directory|الدليل النشط",
    "files": r"file server|خادم الملفات",
    "gpmc": r"gpmc",
    "ca": r"ad cs|certification authority",
    "backup": INTENTS["backup_status"],
    "dns": r"dns",
    "dhcp": r"dhcp",
}
READ = r"\b(?:show|check|list|inspect|read|review|audit|what|status|report|display|اعرض|عرض|افحص|فحص|تحقق|ما|حالة|راجع)\b"
INSTALL = r"\b(?:install|add|set up|deploy|provision|enable|need|needs|configure|ثبت|تثبيت|أضف|اضف|تنصيب|نحتاج|فعل|فعّل)\b"
CREATE = (
    INSTALL
    + r"|\b(?:create|make|build|set up|establish|provision|أنشئ|جهز|أريد|اريد|قم بإنشاء|اضافة|أضِف|انشئ|إنشاء|انشاء|اعمل)\b"
)
IP = r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b"


@dataclass
class Dialogue:
    context: dict = field(default_factory=dict)
    pending: list = field(default_factory=list)
    remaining: list = field(default_factory=list)
    company: dict = field(default_factory=dict)


def find(pattern, text):
    return re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.I)


def interpret(part, provider):
    specific = None
    grant = re.fullmatch(
        r"(?:give group|امنح مجموعة)\s+([a-z0-9_-]+)\s+(?:read access to folder|قراءة مجلد)\s+([a-z0-9_-]+)",
        part,
        re.I,
    )
    if grant:
        specific = ("folder_read", {"name": grant.group(2), "group": grant.group(1)})
    elif (
        find(r"iis|خادم الويب", part)
        and re.search(READ, part, re.I)
        and not re.search(CREATE, part, re.I)
    ):
        specific = ("iis_health", {})
    elif re.fullmatch(
        r"(?:create lab certificate|أنشئ شهادة مختبر)(?:\s+\S+)?", part, re.I
    ):
        specific = ("lab_cert", {})
    if specific:
        if provider == "offline":
            choices = {
                "iis_health": ["iis_health", "role"],
                "lab_cert": ["lab_cert", "certificates"],
                "folder_read": ["permissions", "folder_read"],
            }
            if offline.runtime.infer(part, choices[specific[0]]) != specific[0]:
                raise Problem("model_disagreement")
        elif (
            provider != "local"
            and providers.select(provider, providers.concepts(part)) != specific[0]
        ):
            raise Problem("ambiguous")
        return specific
    parent = None
    container = re.search(
        r"\s+(?:in|inside|under|في|داخل)\s+(?:the\s+)?(?:ou|organizational unit|وحدة تنظيمية)\s+([a-z][a-z0-9_-]{0,19})$",
        part,
        re.I,
    )
    if container:
        parent = container.group(1)
        part = part[: container.start()]
    reading = bool(re.search(READ, part, re.I))
    creating = bool(re.search(CREATE, part, re.I))
    if reading and creating:
        raise Problem("ambiguous")
    matches = [k for k, p in INTENTS.items() if find(p, part)]
    roles = [k for k, p in ROLES.items() if find(p, part)]
    if "policy" in matches and "group" in matches:
        matches.remove("group")
    if "group" in matches and "security" in matches:
        matches.remove("security")
    if "firewall" in matches and "security" in matches:
        matches.remove("security")
    if "permissions" in matches and "folder" in matches:
        matches.remove("folder")
    if "directory" in matches and "forest" in matches:
        matches.remove("directory")
    if len(matches) > 1 and "inventory" in matches:
        matches.remove("inventory")
    if len(matches) > 1 and "directory" in matches:
        matches.remove("directory")
    if reading and "forest" in matches:
        matches = ["directory"]
    if (
        creating
        and matches == ["firewall"]
        and re.search(r"only|rule|port|قاعدة|منفذ", part)
    ):
        raise Problem("unsupported")
    if matches == ["firewall"] and re.search(r"enable|فعّل|فعل|تفعيل", part, re.I):
        matches = ["enable_firewall"]
    elif (
        roles
        and not reading
        and creating
        and (not matches or matches[0] in {"inventory", "directory", "backup_status"})
    ):
        if len(roles) != 1:
            raise Problem("ambiguous")
        matches = ["role"]
    elif reading and not matches and roles:
        matches = ["inventory"]
    if not creating:
        prediction = classifier.rank(part)
        if prediction and (not matches or matches == ["folder"]):
            matches = [prediction]
    if provider == "offline":
        if len(matches) > 1:
            raise Problem("ambiguous")
        predicted = offline.runtime.infer(part)
        if predicted == "unknown":
            raise Problem("ambiguous")
        if not matches:
            if predicted not in READ_TASKS or creating:
                raise Problem("ambiguous")
            matches = [predicted]
        elif predicted != matches[0]:
            raise Problem("model_disagreement")
    if not matches or len(matches) > 1:
        raise Problem("ambiguous")
    kind = matches[0]
    if kind not in (
        "network",
        "security",
        "inventory",
        "permissions",
        "directory",
        "certificates",
        "backup_status",
        "firewall",
    ) and (reading or not creating):
        raise Problem("ambiguous")
    if provider not in {"local", "offline"}:
        hints = providers.concepts(part)
        selected = providers.select(provider, hints)
        if selected != kind:
            raise Problem("ambiguous")
        kind = selected
    if parent and kind not in ("user", "group"):
        raise Problem("unsupported")
    if parent:
        return kind, {"parent": parent}
    return kind, ({"role": roles[0]} if kind == "role" else {})


def slots(kind, part, args, context, reply=False):
    fields = FIELDS[kind]
    if "domain" in fields:
        domains = re.findall(r"(?<![\w.-])(" + DOMAIN + r")(?![\w.-])", part, re.I)
        if len(domains) > 1:
            raise Problem("ambiguous")
        if domains:
            args["domain"] = domains[0]
        elif (
            kind == "record"
            and "domain" in context
            and not re.search(r"[a-z]\.[a-z]", part, re.I)
        ):
            args.setdefault("domain", context["domain"])
    ips = re.findall(IP, part)
    if "ip" in fields and ips:
        if len(ips) != 1:
            raise Problem("invalid")
        args["ip"] = ips[0]
    if "start" in fields:
        if len(ips) > 2:
            raise Problem("invalid")
        for key, value in zip([x for x in ["start", "end"] if x not in args], ips):
            args[key] = value
    if "name" in fields and "name" not in args:
        m = find(INTENTS[kind], part)
        rest = part[m.end() :].strip() if m else (part if reply else "")
        rest = re.sub(
            r"^(?:(?:called|named|for|باسم|اسمها|اسمه|جديد|جديدة|a)\s+|[: ]+)+",
            "",
            rest,
            flags=re.I,
        )
        name = rest.split()[0] if rest else ""
        if (
            name
            and name.lower()
            not in {
                "in",
                "on",
                "with",
                "to",
                "from",
                "at",
                "for",
                "في",
                "من",
                "الى",
                "إلى",
                "عنوان",
                "named",
                "called",
                "باسم",
            }
            and not re.fullmatch(IP, name)
        ):
            args["name"] = name
    return [k for k in fields if not args.get(k)]


def plan(req: Request, dialog: Dialogue):
    msg = req.text.strip()
    if re.search(r"employees?|departments?|staff|موظف|أقسام|اقسام", msg, re.I):
        msg = re.sub(r"\s+&\s+", " and ", msg)
    if re.search(SECRET, msg, re.I):
        raise Problem("secret")
    if (
        not msg
        or re.search(UNSAFE, msg, re.I)
        or re.search(r'[<>{}\[\]$|\\&"' "\x00-\x08]", msg)
    ):
        raise Problem("unsupported")
    from .company import company_request

    result = company_request(msg, req.provider, dialog)
    if result is not None:
        return result
    ctx = dict(dialog.context)
    actions = []
    parts = [
        p.strip().rstrip(".!?؟")
        for p in re.split(
            r"[,،;\n]+|(?<=[.!?])\s+(?=[a-zA-Z\u0600-\u06ff])|\s+(?:and then|then|and|ثم|و)\s+|\s+و(?=أنشئ|انشئ|ثبت|أضف|اعرض)",
            msg,
            flags=re.I,
        )
        if p.strip()
    ]
    if not parts or len(parts) > 8:
        raise Problem("ambiguous")
    # A leading verb can govern a list of objects, as in "Install DNS and IIS".
    for i in range(1, len(parts)):
        if re.search(CREATE, parts[i - 1], re.I) and not re.search(
            CREATE + "|" + READ, parts[i], re.I
        ):
            if any(
                find(pattern, parts[i])
                for pattern in (*INTENTS.values(), *ROLES.values())
            ):
                parts[i] = ("install " if any(find(p, parts[i]) for p in ROLES.values()) else "create ") + parts[i]
    pending = dialog.pending
    if pending and len(parts) + len(dialog.remaining) + len(pending[0]) > 8:
        raise Problem("ambiguous")
    if pending:
        actions, kind, args = pending
        actions = actions.copy()
        args = args.copy()
        parts += dialog.remaining
    while parts:
        part = parts.pop(0)
        if not pending:
            if re.search(
                r"(?:in (?:that|the same) (?:ou|department)|في نفس (?:القسم|الوحدة))$",
                part,
                re.I,
            ):
                if not ctx.get("ou"):
                    raise Problem("ambiguous")
                part = re.sub(
                    r"(?:in (?:that|the same) (?:ou|department)|في نفس (?:القسم|الوحدة))$",
                    "in OU " + ctx["ou"],
                    part,
                    flags=re.I,
                )
            kind, args = interpret(part, req.provider)
        missing = slots(kind, part, args, ctx, bool(pending))
        pending = None
        if missing:
            # Discard invalid partial values before retaining a conversation.
            dummy = {
                "name": "lab",
                "domain": "lab.test",
                "ip": "10.0.0.2",
                "start": "10.0.0.1",
                "end": "10.0.0.254",
            }
            if kind != "scope":
                Step(kind=kind, args={**{x: dummy[x] for x in missing}, **args})
            dialog.pending = [actions, kind, args]
            dialog.remaining = parts
            return {"missing": missing, "kind": kind}
        step = Step(kind=kind, args=args)
        if kind in ("forest", "zone", "record"):
            ctx["domain"] = step.args["domain"]
        if kind == "ou":
            ctx["ou"] = step.args["name"]
        if "parent" in step.args:
            ctx["ou"] = step.args["parent"]
        actions.append(step)
    dialog.pending = []
    dialog.remaining = []
    steps = order(actions)
    dialog.context = ctx
    return steps


def order(actions):
    result = {}

    def add(step):
        if step.key() in result and result[step.key()] != step:
            raise Problem("conflict")
        result[step.key()] = step

    for s in actions:
        if s.kind == "baseline" and "departments" in s.args:
            for dept in s.args["departments"].split(","):
                add(Step(kind="ou", args={"name": dept}))
        if s.kind in {"share", "roster"}:
            dept = s.args.get("parent", s.args.get("name"))
            add(Step(kind="ou", args={"name": dept}))
            add(Step(kind="group", args={"name": s.args["group"], "parent": dept}))
        if s.kind == "share":
            add(Step(kind="folder", args={"name": dept}))
            add(Step(kind="folder_read", args=s.args))
        if s.kind == "folder_read":
            add(Step(kind="role", args={"role": "files"}))
            add(Step(kind="folder", args={"name": s.args["name"]}))
            if "group/" + s.args["group"] not in result:
                add(Step(kind="group", args={"name": s.args["group"]}))
        if "parent" in s.args:
            add(Step(kind="ou", args={"name": s.args["parent"]}))
        if s.kind in DEPENDS:
            add(Step(kind="role", args={"role": DEPENDS[s.kind]}))
        add(s)
    if len([s for s in result.values() if s.kind == "forest"]) > 1:
        raise Problem("conflict")
    domain_scope = any(s.kind == "scope" and "domain" in s.args for s in actions)
    return sorted(
        result.values(),
        key=lambda s: {
            "role": 2 if domain_scope and s.args.get("role") == "dhcp" else 0,
            "forest": 1,
            "zone": 2,
            "ou": 2,
            "record": 4,
            "folder_read": 5,
            "roster": 4,
            "share": 6,
            "baseline": 7,
            "scope": 8 if "domain" in s.args else 3,
        }.get(s.kind, 3),
    )

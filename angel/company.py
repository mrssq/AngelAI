"""Turn a bilingual company brief into independently checked catalog operations."""

import re

from . import offline
from .catalog import DOMAIN, Problem, Step

ALIASES = {
    "تقنية المعلومات": "it",
    "تكنولوجيا المعلومات": "it",
    "تكنولوجيا": "it",
    "الموارد البشرية": "hr",
    "المحاسبة": "accounting",
    "الحسابات": "accounting",
    "المبيعات": "sales",
    "التسويق": "marketing",
    "المالية": "finance",
    "الدعم": "support",
    "الهندسة": "engineering",
    "human resources": "hr",
    "information technology": "it",
}


def departments(text):
    text = text.lower()
    for key, value in ALIASES.items():
        text = text.replace(key, value)
    m = re.search(
        r"(?:divided (?:into|among|between)|split (?:between|into|across)|distributed (?:among|across)|across|(?:employees?|staff)\s+in|departments?\s*(?:are|include|:)|أقسام|اقسام|الأقسام|الاقسام)\s*[:：]?\s*(?:\d+\s+departments?[: ]+)?(.+?)(?:\s+departments?\b|,?\s+(?:and\s+)?(?:with|using|including|create|set up|configure|deploy|install|provide|domain|active directory|dns|dhcp|on|for)\b|[.؛;\n]|،?\s+(?:و?أنشئ|و?انشئ|و?جهز|و?أضف|و?قم|و?اضبط|و?تكوين)\b|$)",
        text,
    )
    if not m:
        m = re.search(
            r"\b([a-z][a-z0-9_-]*(?:\s*(?:,\s*(?:and )?| and )[a-z][a-z0-9_-]*)+)\s+departments?\b",
            text,
        )
    if not m:
        return []
    return parse_names(m[1])


def parse_names(text):
    names = [
        s.strip().lower()
        for s in re.split(
            r"\s*[,،]\s*(?:and\s+|و\s*)?|\s+and\s+|\s+و\s*",
            text.strip(" .,،"),
            flags=re.I,
        )
        if s.strip()
    ]
    if (
        not 1 <= len(names) <= 8
        or len(set(names)) != len(names)
        or any(not re.fullmatch("[a-z][a-z0-9_-]{0,14}", n) for n in names)
    ):
        return []
    for n in names:
        Step(kind="ou", args={"name": n})
    return names


def company_request(msg, provider, dialog):
    from .language import CREATE, IP, order

    text = msg.lower().translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    draft = dialog.company.copy()
    if not draft:
        organization = re.search(r"\b(?:company|organization|business|firm|infrastructure|enterprise)\b|شركة|مؤسسة|بنية تحتية", text)
        if not (
            re.search(r"\b(?:employees?|staff|departments)\b|موظف|أقسام|اقسام", text)
            and re.search(
                r"\b(?:company|infrastructure|employees|organization|departments)\b|شركة|مؤسسة|بنية تحتية|موظفين|أقسام",
                text,
            )
            and (organization or re.search(
                r"active directory|\bdomain\b|dns|dhcp|مجال|دومين|الدليل النشط", text
            ))
        ):
            return None
        if dialog.pending or not re.search(
            CREATE
            + r"|organize|prepare|deploy|provision|configure|setup|setting up|إعداد|اعداد|تجهيز|تكوين|هيئ|نظّم|أسس",
            text,
            re.I,
        ):
            raise Problem("ambiguous")
        if re.search(
            r"\b(?:without|except|exclude|only|instead|avoid|don't|skip|external|public|delete|disable|administrator|passwords?)\b|بدون|باستثناء|فقط|تجنب|دون |عامّة",
            text,
        ):
            raise Problem("unsupported")
        if re.search(r"\b(?:inactive|unlinked|no|excluding|existing domain)\b|غير نشط|غير مرتبطة", text):
            raise Problem("unsupported")
        complete = bool(organization and (
            re.search(r"\b(?:complete|full|entire)\s+(?:company |server |windows server )?(?:setup|deployment|infrastructure|network|environment|services)|بنية تحتية كاملة|تجهيز كامل", text)
            or not re.search(r"\b(?:ad|domain|forest|dns|dhcp|gpos?|iis|users?|accounts?|shares?|groups?)\b|active directory|file server|مجال|دومين|حسابات|مشاركات|مجموعات", text)
        ))
        units = departments(text)
        if provider == "offline":
            proposal = offline.runtime.infer(text, ["company", "inventory"])
            if not isinstance(proposal, dict) or proposal.get("intent") != "company":
                raise Problem("model_disagreement")
            # Only accept extracted names grounded in the original brief.
            # Keep a complete explicit list if the small model omits a unit.
            if not units:
                extracted = proposal.get("departments", [])
                normalized = text
                for key, value in ALIASES.items():
                    normalized = normalized.replace(key, value)
                if extracted and all(isinstance(unit, str) for unit in extracted):
                    candidate = parse_names(",".join(extracted))
                    if candidate and all(
                        re.search(r"(?<![\w-])" + re.escape(unit) + r"(?![\w-])", normalized)
                        and unit not in {"dns", "dhcp", "iis", "gpo", "ad", "ou", "windows", "server", "domain"}
                        for unit in candidate
                    ):
                        units = candidate
        elif provider != "local":
            # No raw organization details are sent to online classifiers.
            raise Problem("company_provider")
        draft = {
            "provider": provider,
            "departments": units,
            "users": complete or bool(re.search(r"\b(?:users?|accounts?|employees?|staff)\b|موظف|حسابات|مستخدم", text)),
            "groups": bool(re.search(r"groups?|مجموعات", text)),
            "policy": complete or bool(re.search(r"\bgpo|group polic|سياس|نهج", text)),
            "shares": complete or bool(re.search(r"shares?|shared folders?|file server|مشارك|خادم الملفات", text)),
            "dhcp": complete or "dhcp" in text,
            "dns": True,
            "iis": bool(re.search(r"\biis\b|web server|خادم الويب", text)),
        }
        n = re.search(r"\b([1-9][0-9]{0,3})\s*(?:employees?|staff|موظف)", text)
        if n:
            draft["employees"] = int(n[1])
    elif provider != draft["provider"]:
        raise Problem("company_provider")
    elif draft.get("awaiting") == "departments":
        draft["departments"] = parse_names(text)
    elif (
        draft.get("awaiting") == "employees"
        and text.isascii()
        and text.isdigit()
        and len(text) <= 3
    ):
        draft["employees"] = int(text)
    domains = set(re.findall(r"(?<![\w.-])(" + DOMAIN + r")(?![\w-]|\.\w)", text, re.I))
    if len(domains) > 1:
        raise Problem("ambiguous")
    if domains:
        value = domains.pop()
        if draft.get("domain") and value != draft["domain"]:
            raise Problem("conflict")
        draft["domain"] = value
    ips = re.findall(IP, text)
    if ips:
        if not draft["dhcp"] or len(ips) != 2:
            raise Problem("invalid")
        draft["scope"] = Step(
            kind="scope", args=dict(name="office", start=ips[0], end=ips[1])
        ).args
    names = draft["departments"]

    def ask(field):
        draft["awaiting"] = field
        dialog.company = draft
        return {
            "kind": "company",
            "missing": [field],
            "outline": {k: v for k, v in draft.items() if k != "awaiting"},
        }

    if not draft.get("domain"):
        return ask("domain")
    if not names:
        return ask("departments")
    if draft["users"] and not len(names) <= draft.get("employees", 0) <= min(
        100 * len(names), 300
    ):
        return ask("employees")
    if draft["dhcp"] and "scope" not in draft:
        return ask("dhcp_range")
    actions = []

    def add(kind, **args):
        actions.append(Step(kind=kind, args=args))

    add("forest", domain=draft["domain"])
    # AD-integrated DNS is created by promotion. Verify that zone after reboot.
    if draft["dns"]:
        add("zone", domain=draft["domain"])
    if draft["dhcp"]:
        add("scope", **draft["scope"], domain=draft["domain"])
    if draft["iis"]:
        add("role", role="iis")
        add("iis_health")
    for i, dept in enumerate(names):
        add("ou", name=dept)
        group = "lab" + dept
        if draft["groups"] or draft["users"] or draft["shares"]:
            add("group", name=group, parent=dept)
        if draft["users"]:
            size, extra = divmod(draft["employees"], len(names))
            add("roster", parent=dept, group=group, count=str(size + int(i < extra)))
        if draft["shares"]:
            add("share", name=dept, group=group)
    if draft["policy"]:
        add("baseline", name="AngelScreenLock", departments=",".join(names))
    result = order(actions)
    dialog.context.update(domain=draft["domain"], departments=names)
    dialog.company = {}
    return result

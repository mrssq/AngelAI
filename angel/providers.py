"""No request text, captured values, history or machine state crosses this boundary."""

import json
import os
import re
from typing import Literal

import httpx

from .catalog import FIELDS, Problem, Strict


class Choice(Strict):
    intent: Literal[*FIELDS.keys(), "unknown"]


MODELS = {
    "openai": "gpt-4.1-mini",
    "gemini": "gemini-2.5-flash",
    "ollama": "qwen3:0.6b",
}


def model(provider):
    return os.getenv("ANGEL_" + provider.upper() + "_MODEL", MODELS[provider])


# Keep only task vocabulary, including Arabic concepts. Reconstruct from this
# dictionary to prevent passing even the original capitalization to a provider.
VOCAB = {
    word: word
    for word in [
        "check",
        "inspect",
        "list",
        "read",
        "state",
        "show",
        "review",
        "information",
        "status",
        "what",
        "details",
        "machine",
        "server",
        "inventory",
        "health",
        "add",
        "build",
        "deploy",
        "create",
        "install",
        "need",
        "needs",
        "configure",
        "make",
        "enable",
        "install",
        "installed",
        "set",
        "up",
        "active",
        "directory",
        "domain",
        "services",
        "ad",
        "ds",
        "controller",
        "forest",
        "organizational",
        "unit",
        "ou",
        "security",
        "group",
        "policy",
        "gpo",
        "account",
        "user",
        "folder",
        "permissions",
        "access",
        "rights",
        "file",
        "acl",
        "network",
        "connection",
        "adapters",
        "interfaces",
        "connectivity",
        "dns",
        "zone",
        "record",
        "host",
        "dhcp",
        "pool",
        "scope",
        "web",
        "iis",
        "gpmc",
        "firewall",
        "profiles",
        "antivirus",
        "defender",
        "protection",
        "certificates",
        "pki",
        "certificate",
        "expiry",
        "tls",
        "backup",
        "copies",
        "successful",
        "roles",
        "features",
        "role",
        "أنشئ",
        "انشئ",
        "إنشاء",
        "انشاء",
        "ثبت",
        "تثبيت",
        "أضف",
        "اضف",
        "اعرض",
        "افحص",
        "فحص",
        "تحقق",
        "حالة",
        "فعل",
        "راجع",
        "حساب",
        "مستخدم",
        "مجموعة",
        "سياسة",
        "نهج",
        "صلاحيات",
        "مجلد",
        "ملفات",
        "نطاق",
        "سجل",
        "منطقة",
        "مجال",
        "غابة",
        "دومين",
        "وحدة",
        "تنظيمية",
        "الأمان",
        "الشهادات",
        "شهادات",
        "خادم",
        "الخادم",
        "السيرفر",
        "الشبكة",
        "الاتصال",
        "جدار",
        "الحماية",
        "النظام",
        "الأدوار",
        "النسخ",
        "الاحتياطي",
        "الدليل",
        "النشط",
    ]
}


def concepts(text):
    return [
        VOCAB[word]
        for word in re.findall(r"[a-z\u0621-\u064a]+", text.lower())
        if word in VOCAB
    ][:32]


def select(provider, hints):
    # Only application constants may leave the interpreter.
    allowed = set(VOCAB.values())
    if not hints or any(h not in allowed for h in hints):
        raise Problem("ambiguous")
    schema = Choice.model_json_schema()
    prompt = (
        "Classify this normalized Windows Server request in English or Arabic. Names and addresses are omitted. "
        "Use role for installing any feature, forest for a new domain, policy for a GPO, directory for domain inspection, "
        "inventory for machine details, security for Defender, network for interfaces, record for an A record. "
        "Use iis_health for IIS checks, lab_cert to create a lab certificate, folder_read for read access. Use unknown if unclear. Return JSON containing intent. Task words: "
        + " ".join(hints)
    )
    name = model(provider)
    if not re.fullmatch("[a-zA-Z0-9_.:-]{1,80}", name):
        raise Problem("provider")
    messages = [{"role": "user", "content": prompt}]
    headers = {}
    if provider == "ollama":
        url = "http://127.0.0.1:11434/api/chat"
        body = dict(
            model=name,
            messages=messages,
            stream=False,
            format=schema,
            options={"temperature": 0},
        )
        if name.startswith("qwen3:"):
            body["think"] = False
    elif provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise Problem("provider")
        url = "https://api.openai.com/v1/chat/completions"
        headers["Authorization"] = "Bearer " + key
        body = dict(
            model=name,
            messages=messages,
            store=False,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "task", "strict": True, "schema": schema},
            },
        )
    elif provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise Problem("provider")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent"
        headers["x-goog-api-key"] = key
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": schema,
            },
        }
    else:
        raise Problem("provider")
    try:
        with httpx.Client(
            timeout=60, trust_env=False, follow_redirects=False
        ) as client:
            result = (
                client.post(url, json=body, headers=headers).raise_for_status().json()
            )
        if provider == "ollama":
            raw = result["message"]["content"]
        elif provider == "openai":
            raw = result["choices"][0]["message"]["content"]
        else:
            raw = result["candidates"][0]["content"]["parts"][0]["text"]
        choice = Choice.model_validate(json.loads(raw)).intent
        if choice == "unknown":
            raise Problem("ambiguous")
        return choice
    except Problem:
        raise
    except Exception:
        raise Problem("provider") from None

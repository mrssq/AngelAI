"""Small on-device TF-IDF nearest-example model, restricted to observation tasks.

Training phrases are part of the distribution. No training on operator data.
"""

import math
import re
from collections import Counter

TRAIN = {
    "inventory": [
        "what is installed",
        "what is running on this machine",
        "which services are installed",
        "tell me about this machine",
        "show machine details",
        "ماذا تم تثبيته",
        "معلومات الجهاز",
        "مواصفات الجهاز",
    ],
    "network": [
        "are my nics connected",
        "which connections are up",
        "is the connection working",
        "check link status",
        "هل الاتصال يعمل",
        "هل الاتصال متاح",
        "حالة الاتصال",
    ],
    "security": [
        "is antivirus running",
        "antivirus protection",
        "is real time protection working",
        "هل مضاد الفيروسات يعمل",
        "حالة مضاد الفيروسات",
        "الحماية من الفيروسات",
    ],
    "certificates": [
        "anything expiring soon",
        "check tls expiry dates",
        "ssl expiry",
        "متى ينتهي التشفير",
        "صلاحية شهادات التشفير",
    ],
    "backup_status": [
        "last successful copy",
        "last recovery point",
        "متى آخر نسخة ناجحة",
        "متى كان آخر نسخ",
    ],
    "firewall": [
        "check packet filtering",
        "packet filter profiles",
        "حالة تصفية الحزم",
    ],
    "permissions": [
        "access rules on the lab folder",
        "folder access rights",
        "حقوق الوصول للمجلد",
    ],
}


def features(text):
    tokens = re.findall(r"[a-z\u0621-\u064a]+", text.lower())
    return Counter(
        token[i : i + 3]
        for w in tokens
        for token in [" " + w + " "]
        for i in range(len(token) - 2)
    )


DATA = [(k, features(phrase)) for k, phrases in TRAIN.items() for phrase in phrases]
DOCS = Counter(term for _, row in DATA for term in row)


def vector(counter):
    weights = {
        t: c * (1 + math.log((1 + len(DATA)) / (1 + DOCS[t])))
        for t, c in counter.items()
    }
    norm = math.sqrt(sum(v * v for v in weights.values())) or 1
    return {t: v / norm for t, v in weights.items()}


INDEX = [(label, vector(row)) for label, row in DATA]


def rank(text):
    query = vector(features(text))
    scores = Counter()
    for label, v in INDEX:
        scores[label] = max(
            scores[label], sum(query.get(t, 0) * w for t, w in v.items())
        )
    (best, a), (_, b) = scores.most_common(2)
    return best if a >= 0.58 and a - b >= 0.14 else None

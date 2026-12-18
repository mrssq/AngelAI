"""The sole input contract shared by language planning, persistence and execution."""

import ipaddress
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ROLES = {
    "dns": "DNS",
    "dhcp": "DHCP",
    "iis": "Web-Server",
    "ad": "AD-Domain-Services",
    "gpmc": "GPMC",
    "files": "FS-FileServer",
    "backup": "Windows-Server-Backup",
    "ca": "ADCS-Cert-Authority",
}
# Each entry declares exactly the fields that a client can set.
FIELDS = {
    "iis_health": (),
    "lab_cert": ("domain",),
    "folder_read": ("name", "group"),
    "roster": ("parent", "group", "count"),
    "share": ("name", "group"),
    "baseline": ("name",),
    "inventory": (),
    "network": (),
    "security": (),
    "certificates": (),
    "backup_status": (),
    "directory": (),
    "permissions": (),
    "firewall": (),
    "role": ("role",),
    "forest": ("domain",),
    "zone": ("domain",),
    "record": ("domain", "name", "ip"),
    "scope": ("name", "start", "end"),
    "ou": ("name",),
    "user": ("name",),
    "group": ("name",),
    "policy": ("name",),
    "folder": ("name",),
    "enable_firewall": (),
}
READ = {
    "iis_health",
    "inventory",
    "network",
    "security",
    "certificates",
    "backup_status",
    "directory",
    "permissions",
    "firewall",
}
NEEDS_DC = {
    "roster",
    "share",
    "baseline",
    "folder_read",
    "ou",
    "group",
    "user",
    "policy",
    "directory",
}
DEPENDS = {
    "forest": "ad",
    "zone": "dns",
    "record": "dns",
    "scope": "dhcp",
    "policy": "gpmc",
    "baseline": "gpmc",
    "share": "files",
    "folder": "files",
}
CONFIRM = {
    "lab_cert",
    "folder_read",
    "role",
    "forest",
    "enable_firewall",
    "zone",
    "scope",
    "record",
}
DOMAIN = r"[a-zA-Z][a-zA-Z0-9-]{0,13}[a-zA-Z0-9]?\.(?:test|example)"
PRIVATE = tuple(
    map(ipaddress.ip_network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Step(Strict):
    kind: str
    args: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_args(self):
        expected = set(FIELDS.get(self.kind, ()))
        if self.kind in ("user", "group") and "parent" in self.args:
            expected.add("parent")
        if self.kind == "scope" and "domain" in self.args:
            expected.add("domain")
        if self.kind == "baseline" and "departments" in self.args:
            expected.add("departments")
            units = self.args["departments"].lower().split(",")
            if not 1 <= len(units) <= 8 or len(set(units)) != len(units):
                raise ValueError("Invalid policy targets")
            for unit in units:
                if len(unit) > 15:
                    raise ValueError("Invalid department")
                Step(kind="ou", args={"name": unit})
        if self.kind not in FIELDS or set(self.args) != expected:
            raise ValueError("Unsupported action or fields")
        for field, value in self.args.items():
            if (
                self.kind == "roster"
                and field == "count"
                and not re.fullmatch(r"(?:[1-9]|[1-9][0-9]|100)", value)
            ):
                raise ValueError("Department size must be 1 to 100")
            if field == "role" and value not in ROLES:
                raise ValueError("Unknown role")
            if field == "group" and not re.fullmatch(
                r"lab[a-z0-9_-]{1,17}", value, re.I
            ):
                raise ValueError("A managed Lab group is required")
            if field in {"name", "parent"}:
                pattern = (
                    r"[a-zA-Z][a-zA-Z0-9_-]{0,19}"
                    if self.kind != "record"
                    else r"[a-zA-Z](?:[a-zA-Z0-9-]{0,18}[a-zA-Z0-9])?"
                )
                if not re.fullmatch(pattern, value) or value.lower() in {
                    "admin",
                    "administrator",
                    "administrators",
                    "guest",
                    "krbtgt",
                    "system",
                    "everyone",
                    "default",
                    "con",
                    "prn",
                    "aux",
                    "nul",
                    *(f"{p}{i}" for p in ["com", "lpt"] for i in range(10)),
                }:
                    raise ValueError("Use a short, non-reserved lab name")
            if field == "domain" and (
                not re.fullmatch(DOMAIN, value, re.IGNORECASE) or "-." in value
            ):
                raise ValueError("Use a two-part .test or .example domain")
            if field in {"ip", "start", "end"}:
                addr = ipaddress.IPv4Address(value)
                if not any(addr in net for net in PRIVATE) or addr.packed[-1] in {
                    0,
                    255,
                }:
                    raise ValueError("Expected a private /24 host address")
            self.args[field] = value.lower()
        if self.kind in {"roster", "share"}:
            dept = self.args.get("parent", self.args.get("name"))
            if len(dept) > 15 or self.args["group"] != "lab" + dept:
                raise ValueError("Department and managed group must agree")
        if self.kind == "scope":
            start, end = map(
                ipaddress.IPv4Address, (self.args["start"], self.args["end"])
            )
            if start >= end or start.packed[:3] != end.packed[:3]:
                raise ValueError("Use an ascending range within one /24")
        return self

    def key(self):
        return (
            self.kind
            + "/"
            + "/".join(
                self.args[f] for f in FIELDS[self.kind] if f not in ("ip", "end")
            )
        )


class Request(Strict):
    text: str = Field(min_length=1, max_length=1500)
    provider: Literal["local", "offline", "openai", "gemini", "ollama"] = "local"
    conversation: str = Field(pattern=r"^[a-zA-Z0-9-]{1,64}$")
    language: Literal["en", "ar"] = "en"


class Approval(Strict):
    approve: bool

    @model_validator(mode="after")
    def check_approval(self):
        if self.approve is not True:
            raise ValueError("Explicit approval required")
        return self

    confirmation: str = ""
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class Problem(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)

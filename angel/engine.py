"""Persist previews and checkpoints. All writes revalidate state under one lock."""

import hashlib
import json
import threading
import time
import uuid

from .catalog import CONFIRM, DEPENDS, NEEDS_DC, READ, Problem, Step
from .migrations import upgrade
from .storage import connect


def fingerprint(p):
    data = [
        p[k]
        for k in (
            "id",
            "target",
            "identity",
            "actor",
            "created",
            "steps",
            "before",
            "high",
            "provider",
        )
    ]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def prereq(s, f):
    if s.kind not in READ and f["restart"]:
        return "restart"
    if s.kind in NEEDS_DC and not f["domain"]:
        return "domain_required"
    if s.kind == "scope" and "domain" in s.args:
        if not f["domain"]:
            return "domain_required"
        if f["domain"].lower() != s.args["domain"]:
            return "conflict"
        if "staticIPv4" in f:
            prefix = s.args["start"].rsplit(".", 1)[0]
            local = [ip for ip in f["staticIPv4"] if ip.rsplit(".", 1)[0] == prefix]
            if len(local) != 1 or int(s.args["start"].split(".")[-1]) <= int(local[0].split(".")[-1]) <= int(s.args["end"].split(".")[-1]):
                return "prerequisite"
    if s.kind in DEPENDS and DEPENDS[s.kind] not in f["roles"]:
        return "role_required"
    if s.kind == "record" and s.args["domain"] not in f["zones"]:
        return "zone_required"
    return None


class Engine:
    def __init__(self, path, adapter):
        self.path = path
        self.adapter = adapter
        self.lock = threading.Lock()
        upgrade(path, adapter.simulated)
        with connect(path) as db:
            for (body,) in db.execute("select body from plans").fetchall():
                p = json.loads(body)
                if p["status"] == "running":
                    self.save(p, "interrupted", db=db)
                if p["status"] == "preview":
                    self.save(p, "expired", db=db)

    def save(self, p, status, step=None, evidence=None, db=None):
        if db is None:
            with connect(self.path) as conn:
                self.save(p, status, step, evidence, conn)
            return
        if status not in (
            "checking",
            "applying",
            "skipped",
            "observed",
            "matched",
            "simulated_step",
        ):
            p["status"] = status
        event = {
            "time": time.time(),
            "status": status,
            "step": step,
            "evidence": evidence,
        }
        p["events"].append(event)
        db.execute("insert or replace into plans values(?,?)", (p["id"], json.dumps(p)))
        db.execute(
            "insert into audit(plan,entry) values(?,?)", (p["id"], json.dumps(event))
        )

    def get(self, pid):
        with connect(self.path) as db:
            row = db.execute("select body from plans where id=?", (pid,)).fetchone()
        if not row:
            raise Problem("missing")
        return json.loads(row[0])

    def history(self):
        with connect(self.path) as db:
            return [
                json.loads(row[0])
                for row in db.execute(
                    'select body from plans order by json_extract(body,"$.created") desc limit 100'
                )
            ]

    def facts(self, inventory=None):
        facts = dict(inventory) if inventory is not None else self.adapter.facts()
        with connect(self.path) as db:
            marker = db.execute(
                "select entry from audit where json_extract(entry, '$.status')='restart_required' order by seq desc limit 1"
            ).fetchone()
        if marker:
            checkpoint = json.loads(marker[0])["evidence"]
            if checkpoint and checkpoint.get("boot") == facts.get("boot"):
                facts["restart"] = True
        return facts

    def preview(self, steps, provider):
        if not self.lock.acquire(False):
            raise Problem("busy")
        try:
            a = self.adapter
            facts = self.facts()
            future = {
                **facts,
                "roles": list(facts["roles"]),
                "zones": list(facts["zones"]),
            }
            before = []
            blocked = None
            for s in steps:
                reason = prereq(s, future)
                if reason:
                    blocked = reason
                if (
                    s.kind == "role"
                    and not a.simulated
                    and s.args["role"] in facts["roles"]
                ):
                    info = {"present": True, "source": "Get-WindowsFeature"}
                elif s.kind == "inventory":
                    info = facts
                elif prereq(s, facts) or s.kind in {"folder_read", "share", "roster", "baseline"}:
                    info = {"deferred": True}
                else:
                    info = a.inspect(s)
                before.append(info)
                if s.kind == "role":
                    future["roles"].append(s.args["role"])
                if s.kind == "forest":
                    if facts["domain"] and facts["domain"].lower() != s.args["domain"]:
                        blocked = "conflict"
                    future["domain"] = s.args["domain"]
                    future["zones"].append(s.args["domain"])
                if s.kind in ("zone", "forest"):
                    future["zones"].append(s.args["domain"])
            p = dict(
                id=uuid.uuid4().hex,
                created=time.time(),
                simulated=a.simulated,
                target=a.target,
                identity=a.identity,
                actor=a.actor,
                steps=[s.model_dump() for s in steps],
                before=before,
                provider=provider,
                events=[],
                high=any(
                    (s.kind in CONFIRM or (not a.simulated and s.kind not in READ))
                    and not b.get("present")
                    for s, b in zip(steps, before)
                ),
                error=blocked,
            )
            p["digest"] = fingerprint(p)
            for old in self.history():
                if old["status"] == "preview" and old["steps"] == p["steps"]:
                    self.save(old, "expired")
            self.save(p, "blocked" if blocked else "preview")
            return p
        finally:
            self.lock.release()

    def cancel(self, pid):
        if not self.lock.acquire(False):
            raise Problem("busy")
        try:
            p = self.get(pid)
            if p["status"] != "preview":
                raise Problem("stale")
            self.save(p, "cancelled")
            return p
        finally:
            self.lock.release()

    def approve(self, pid, approval, background=True):
        if not self.lock.acquire(False):
            raise Problem("busy")
        try:
            p = self.get(pid)
            a = self.adapter
            if (
                not approval.approve
                or p["status"] != "preview"
                or not (approval.digest == p["digest"] == fingerprint(p))
            ):
                raise Problem("stale")
            if (
                p["identity"] != a.identity
                or p["actor"] != a.actor
                or time.time() - p["created"] > 900
            ):
                self.save(p, "expired")
                raise Problem("stale")
            if p["high"] and approval.confirmation != (
                "SIMULATE" if a.simulated else a.target
            ):
                raise Problem("confirm")
            self.save(p, "running")
            if background:
                threading.Thread(target=self.run, args=(p,), daemon=False).start()
        except Exception:
            self.lock.release()
            raise
        if not background:
            self.run(p)
        return self.get(pid)

    def run(self, p):
        try:
            a = self.adapter
            facts = None
            for i, data in enumerate(p["steps"]):
                s = Step.model_validate(data)
                self.save(p, "checking", i)
                # Every worker invocation still checks identity, restart flags
                # and resource state. Refresh the feature list after role changes.
                if facts is None or a.simulated or s.kind == "inventory":
                    facts = self.facts()
                reason = prereq(s, facts)
                if reason:
                    raise Problem(reason)
                current = facts if s.kind == "inventory" else a.inspect(s)
                if s.kind in READ:
                    if not current:
                        raise Problem("unverified")
                    self.save(p, "observed", i, current)
                    continue
                if current.get("present") is True:
                    self.save(p, "skipped", i, current)
                    continue
                if current.get("present") is not False:
                    raise Problem("unverified")
                if p["before"][i].get("present"):
                    raise Problem("stale")
                self.save(p, "applying", i)
                if a.apply(s):
                    self.save(p, "restart_required", i, {"boot": facts.get("boot")})
                    return
                check = a.inspect(s)
                if check.get("present") is not True:
                    raise Problem("unverified")
                self.save(p, "simulated_step" if a.simulated else "matched", i, check)
                if s.kind in {"role", "zone", "forest"}:
                    facts = None
            self.save(p, "simulated" if a.simulated else "verified")
        except Exception as e:
            p["error"] = e.code if isinstance(e, Problem) else "unexpected"
            self.save(p, "interrupted" if p["error"] == "interrupted" else "failed")
        finally:
            self.lock.release()

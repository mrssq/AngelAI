"""Transactional database upgrades. A future schema must never be downgraded."""

from .catalog import Problem
from .storage import connect

MIGRATIONS = (
    (
        "create table if not exists plans(id text primary key, body text)",
        "create table if not exists audit(seq integer primary key, plan text, entry text)",
    ),
    (
        "create index if not exists audit_plan_seq on audit(plan,seq)",
        "create index if not exists plans_recent on plans(json_extract(body,'$.created') desc)",
    ),
)


def upgrade(path, simulated):
    with connect(path) as db:
        db.execute("begin immediate")
        current = db.execute("pragma user_version").fetchone()[0]
        if current > len(MIGRATIONS):
            raise Problem("database_version")
        for number, statements in enumerate(MIGRATIONS[current:], current + 1):
            for sql in statements:
                db.execute(sql)
            db.execute(f"pragma user_version={number}")
        if simulated:
            db.execute(
                "create table if not exists resources(id text primary key, value text)"
            )
        if db.execute("pragma quick_check").fetchone()[0] != "ok":
            raise Problem("database_error")

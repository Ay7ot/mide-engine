"""SQLite store for the runtime. Stdlib only, one writer at a time.

The store is the authority: a job row decides whether a unit was launched, so
dispatch commits with synchronous=FULL. Markdown in the data directory stays
the human record; this database is machine-local and rebuildable.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time

SCHEMA_VERSION = 2

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS objectives (
  name TEXT PRIMARY KEY,
  spec TEXT NOT NULL,
  updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  objective TEXT NOT NULL,
  kind TEXT NOT NULL,
  level INTEGER NOT NULL DEFAULT 0,
  repo TEXT,
  state TEXT NOT NULL,
  attempt INTEGER NOT NULL DEFAULT 1,
  max_attempts INTEGER NOT NULL DEFAULT 2,
  fingerprint TEXT,
  unit TEXT,
  worktree TEXT,
  branch TEXT,
  created_at INTEGER NOT NULL,
  started_at INTEGER,
  heartbeat_at INTEGER,
  ended_at INTEGER,
  exit_code INTEGER,
  error_class TEXT,
  verdict TEXT,
  artifact_dir TEXT,
  tokens INTEGER NOT NULL DEFAULT 0,
  summary TEXT
);
CREATE INDEX IF NOT EXISTS jobs_state ON jobs(state);
CREATE INDEX IF NOT EXISTS jobs_objective_kind ON jobs(objective, kind);
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id INTEGER NOT NULL,
  agent TEXT NOT NULL,
  model TEXT NOT NULL,
  exit_code INTEGER,
  tokens_in INTEGER NOT NULL DEFAULT 0,
  tokens_out INTEGER NOT NULL DEFAULT 0,
  started_at INTEGER NOT NULL,
  ended_at INTEGER,
  transcript TEXT
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts INTEGER NOT NULL,
  kind TEXT NOT NULL,
  source TEXT NOT NULL,
  payload TEXT,
  consumed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS budget_ledger (
  day TEXT NOT NULL,
  objective TEXT NOT NULL,
  jobs INTEGER NOT NULL DEFAULT 0,
  tokens INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, objective)
);
CREATE TABLE IF NOT EXISTS heartbeat (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  ts INTEGER NOT NULL,
  mode TEXT NOT NULL,
  version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS locks (
  name TEXT PRIMARY KEY,
  holder TEXT NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS lessons (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  scope TEXT NOT NULL,
  text TEXT NOT NULL,
  evidence TEXT,
  promoted_at INTEGER
);
CREATE TABLE IF NOT EXISTS opportunities (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  objective TEXT NOT NULL,
  repo TEXT NOT NULL,
  kind TEXT NOT NULL,
  fingerprint TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  score REAL NOT NULL DEFAULT 0,
  state TEXT NOT NULL DEFAULT 'open',
  first_seen INTEGER NOT NULL,
  last_seen INTEGER NOT NULL,
  cooldown_until INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS opportunities_state ON opportunities(state, score);
CREATE TABLE IF NOT EXISTS observer_state (
  source TEXT PRIMARY KEY,
  last_run INTEGER NOT NULL
);
"""

JOB_FIELDS = {
    "state",
    "attempt",
    "unit",
    "worktree",
    "branch",
    "started_at",
    "heartbeat_at",
    "ended_at",
    "exit_code",
    "error_class",
    "verdict",
    "artifact_dir",
    "tokens",
    "summary",
}

OPEN_STATES = ("queued", "running", "verifying", "blocked")

ALLOWED_TRANSITIONS = {
    "queued": {"running", "rejected", "failed", "blocked"},
    "running": {"verifying", "failed"},
    "verifying": {"succeeded", "failed"},
    "failed": {"queued", "blocked"},
    "blocked": {"queued"},
    "succeeded": set(),
    "rejected": set(),
}


class InvalidTransition(Exception):
    pass


def now():
    return int(time.time())


def utc_day(ts=None):
    return time.strftime("%Y-%m-%d", time.gmtime(now() if ts is None else ts))


def connect(path, create=True):
    parent = os.path.dirname(os.path.abspath(path))
    if create:
        os.makedirs(parent, exist_ok=True)
    elif not os.path.exists(path):
        raise RuntimeError("runtime store not found: %s" % path)
    conn = sqlite3.connect(path, timeout=5.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA busy_timeout=5000")
        if create:
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("PRAGMA foreign_keys=ON")
        else:
            conn.execute("PRAGMA query_only=ON")
    except sqlite3.DatabaseError as exc:
        conn.close()
        raise RuntimeError("store is unreadable: %s" % exc)
    return conn


def _dict(row):
    return dict(row) if row is not None else None


class Store:
    def __init__(self, path, create=True):
        self.path = path
        self.conn = connect(path, create=create)

    def close(self):
        self.conn.close()

    # -- schema ---------------------------------------------------------
    def init(self):
        try:
            self.conn.executescript(SCHEMA)
            row = self.conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
        except sqlite3.DatabaseError as exc:
            raise RuntimeError("store is unreadable: %s" % exc)
        if not self.integrity_ok():
            raise RuntimeError("store integrity check failed: %s" % self.path)
        if row is None:
            self.conn.execute(
                "INSERT INTO meta(key, value) VALUES('schema_version', ?)",
                (str(SCHEMA_VERSION),),
            )
        else:
            try:
                current = int(row["value"])
            except ValueError:
                raise RuntimeError("store schema version is unreadable: %r" % row["value"])
            if current > SCHEMA_VERSION:
                raise RuntimeError(
                    "store schema version %s is newer than %s; refusing to run"
                    % (row["value"], SCHEMA_VERSION)
                )
            if current < SCHEMA_VERSION:
                self.conn.execute(
                    "UPDATE meta SET value=? WHERE key='schema_version'",
                    (str(SCHEMA_VERSION),),
                )
        return self

    def integrity_ok(self):
        row = self.conn.execute("PRAGMA integrity_check").fetchone()
        return row is not None and row[0] == "ok"

    def check(self):
        """Validate an existing store without creating or migrating it."""
        try:
            row = self.conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
        except sqlite3.DatabaseError as exc:
            raise RuntimeError("store is unreadable: %s" % exc)
        if row is None:
            raise RuntimeError("store has no schema version; run 'mide runtime init'")
        try:
            current = int(row["value"])
        except ValueError:
            raise RuntimeError("store schema version is unreadable: %r" % row["value"])
        if current < SCHEMA_VERSION:
            raise RuntimeError(
                "store schema version %s; run 'mide runtime init' to migrate to %s"
                % (current, SCHEMA_VERSION)
            )
        if current > SCHEMA_VERSION:
            raise RuntimeError(
                "store schema version %s is newer than %s; refusing to run"
                % (current, SCHEMA_VERSION)
            )
        if not self.quick_check_ok():
            raise RuntimeError("store integrity check failed: %s" % self.path)

    def quick_check_ok(self):
        row = self.conn.execute("PRAGMA quick_check").fetchone()
        return row is not None and row[0] == "ok"

    # -- objectives -----------------------------------------------------
    def upsert_objective(self, name, spec):
        self.conn.execute(
            "INSERT INTO objectives(name, spec, updated_at) VALUES(?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET spec=excluded.spec, updated_at=excluded.updated_at",
            (name, json.dumps(spec, sort_keys=True), now()),
        )

    def get_objective(self, name):
        row = self.conn.execute("SELECT spec FROM objectives WHERE name=?", (name,)).fetchone()
        if row is None:
            return None
        spec = json.loads(row["spec"])
        spec["name"] = name
        return spec

    def list_objectives(self):
        out = []
        for row in self.conn.execute("SELECT name, spec FROM objectives ORDER BY name"):
            spec = json.loads(row["spec"])
            spec["name"] = row["name"]
            out.append(spec)
        return out

    def prune_objectives(self, names):
        names = list(names)
        if not names:
            self.conn.execute("DELETE FROM objectives")
            return
        placeholders = ",".join("?" * len(names))
        self.conn.execute("DELETE FROM objectives WHERE name NOT IN (%s)" % placeholders, names)

    # -- jobs -----------------------------------------------------------
    def enqueue(self, objective, kind, repo=None, level=0, fingerprint=None, max_attempts=2):
        cur = self.conn.execute(
            "INSERT INTO jobs(objective, kind, level, repo, state, max_attempts, fingerprint, created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (objective, kind, level, repo, "queued", max_attempts, fingerprint, now()),
        )
        job_id = cur.lastrowid
        self.event("job.queued", "runtime", {"job": job_id, "objective": objective, "kind": kind})
        return job_id

    def get_job(self, job_id):
        return _dict(self.conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone())

    def list_jobs(self, states=None, objective=None, limit=100, order="desc"):
        sql = "SELECT * FROM jobs"
        clauses = []
        params = []
        if states:
            clauses.append("state IN (%s)" % ",".join("?" * len(states)))
            params.extend(states)
        if objective:
            clauses.append("objective=?")
            params.append(objective)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        direction = "ASC" if order == "asc" else "DESC"
        sql += " ORDER BY id %s LIMIT ?" % direction
        params.append(limit)
        return [_dict(r) for r in self.conn.execute(sql, params)]

    def transition(self, job_id, from_states, to_state, **fields):
        if isinstance(from_states, str):
            from_states = (from_states,)
        for key in fields:
            if key not in JOB_FIELDS:
                raise ValueError("unknown job field: %s" % key)
        job = self.get_job(job_id)
        if job is None:
            raise InvalidTransition("job %s does not exist" % job_id)
        if job["state"] not in from_states:
            raise InvalidTransition(
                "job %s is %s, expected one of %s" % (job_id, job["state"], ",".join(from_states))
            )
        if to_state not in ALLOWED_TRANSITIONS.get(job["state"], set()):
            raise InvalidTransition("job %s cannot go %s -> %s" % (job_id, job["state"], to_state))
        fields["state"] = to_state
        assignments = ", ".join("%s=?" % key for key in fields)
        params = list(fields.values()) + [job_id] + list(from_states)
        cur = self.conn.execute(
            "UPDATE jobs SET %s WHERE id=? AND state IN (%s)"
            % (assignments, ",".join("?" * len(from_states))),
            params,
        )
        if cur.rowcount != 1:
            raise InvalidTransition("job %s changed during transition" % job_id)
        self.event(
            "job." + to_state,
            "runtime",
            {"job": job_id, "from": job["state"], "to": to_state},
        )
        return self.get_job(job_id)

    def set_fields(self, job_id, **fields):
        for key in fields:
            if key not in JOB_FIELDS:
                raise ValueError("unknown job field: %s" % key)
        assignments = ", ".join("%s=?" % key for key in fields)
        self.conn.execute(
            "UPDATE jobs SET %s WHERE id=?" % assignments,
            list(fields.values()) + [job_id],
        )

    def touch(self, job_id, ts=None):
        self.conn.execute("UPDATE jobs SET heartbeat_at=? WHERE id=?", (ts or now(), job_id))

    def active_count(self):
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM jobs WHERE state IN ('running','verifying')"
        ).fetchone()
        return int(row["n"])

    def has_open(self, objective, kind):
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM jobs WHERE objective=? AND kind=? AND state IN (%s)"
            % ",".join("?" * len(OPEN_STATES)),
            (objective, kind) + OPEN_STATES,
        ).fetchone()
        return int(row["n"]) > 0

    def last_job_at(self, objective, kind):
        row = self.conn.execute(
            "SELECT MAX(created_at) AS ts FROM jobs WHERE objective=? AND kind=?",
            (objective, kind),
        ).fetchone()
        return row["ts"]

    def last_job(self, objective, kind):
        return _dict(
            self.conn.execute(
                "SELECT * FROM jobs WHERE objective=? AND kind=? ORDER BY id DESC LIMIT 1",
                (objective, kind),
            ).fetchone()
        )

    # -- events ---------------------------------------------------------
    def event(self, kind, source, payload=None):
        self.conn.execute(
            "INSERT INTO events(ts, kind, source, payload) VALUES(?,?,?,?)",
            (now(), kind, source, json.dumps(payload or {}, sort_keys=True)),
        )

    def list_events(self, limit=50):
        return [_dict(r) for r in self.conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))]

    def count_events(self, kind, since):
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM events WHERE kind=? AND ts>=?", (kind, int(since))
        ).fetchone()
        return int(row["n"])

    # -- opportunities --------------------------------------------------
    def upsert_opportunity(self, objective, repo, kind, fingerprint, title, detail, score, cooldown=21600, age_seconds=0):
        ts = now()
        first_seen = ts - int(age_seconds)
        row = self.conn.execute(
            "SELECT id, state, first_seen FROM opportunities WHERE fingerprint=?", (fingerprint,)
        ).fetchone()
        if row is None:
            cur = self.conn.execute(
                "INSERT INTO opportunities(objective, repo, kind, fingerprint, title, detail, score, state, first_seen, last_seen, cooldown_until) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (objective, repo, kind, fingerprint, title, detail, score, "open", first_seen, ts, ts + int(cooldown)),
            )
            return cur.lastrowid
        state = "open" if row["state"] == "resolved" else row["state"]
        first_seen = min(int(row["first_seen"]), first_seen)
        self.conn.execute(
            "UPDATE opportunities SET objective=?, last_seen=?, first_seen=?, title=?, detail=?, score=?, state=? WHERE id=?",
            (objective, ts, first_seen, title, detail, score, state, row["id"]),
        )
        return row["id"]

    def list_opportunities(self, states=("open",), limit=50):
        states = list(states)
        if not states:
            return []
        placeholders = ",".join("?" * len(states))
        rows = self.conn.execute(
            "SELECT * FROM opportunities WHERE state IN (%s) ORDER BY score DESC, last_seen DESC LIMIT ?" % placeholders,
            states + [limit],
        )
        return [_dict(r) for r in rows]

    def opportunity_groups(self, limit=3):
        rows = self.conn.execute(
            "SELECT repo, kind, COUNT(*) AS count, MAX(score) AS score, "
            "MIN(first_seen) AS first_seen, MAX(title) AS title "
            "FROM opportunities WHERE state='open' GROUP BY repo, kind "
            "ORDER BY score DESC, repo ASC LIMIT ?",
            (int(limit),),
        )
        return [_dict(r) for r in rows]

    def opportunity_group_count(self):
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM (SELECT 1 FROM opportunities "
            "WHERE state='open' GROUP BY repo, kind)"
        ).fetchone()
        return int(row["n"])

    def count_open_opportunities(self):
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM opportunities WHERE state='open'"
        ).fetchone()
        return int(row["n"])

    def dismiss_opportunity(self, opportunity_id):
        cur = self.conn.execute(
            "UPDATE opportunities SET state='dismissed' WHERE id=? AND state='open'",
            (opportunity_id,),
        )
        return cur.rowcount

    def dismiss_matching(self, repo=None, kind=None):
        if not repo and not kind:
            return 0
        clauses = ["state='open'"]
        params = []
        if repo:
            clauses.append("repo=?")
            params.append(repo)
        if kind:
            clauses.append("kind=?")
            params.append(kind)
        cur = self.conn.execute(
            "UPDATE opportunities SET state='dismissed' WHERE " + " AND ".join(clauses),
            params,
        )
        return cur.rowcount

    def resolve_stale(self, repo, kinds, seen, ts, ttl=21600):
        kinds = list(kinds)
        if not kinds:
            return 0
        placeholders = ",".join("?" * len(kinds))
        rows = self.conn.execute(
            "SELECT id, fingerprint FROM opportunities "
            "WHERE repo=? AND state='open' AND kind IN (%s) AND last_seen < ?" % placeholders,
            [repo] + kinds + [int(ts) - int(ttl)],
        ).fetchall()
        resolved = 0
        for row in rows:
            if row["fingerprint"] in seen:
                continue
            self.conn.execute("UPDATE opportunities SET state='resolved' WHERE id=?", (row["id"],))
            resolved += 1
        return resolved

    def resolve_inactive(self, repos):
        rows = self.conn.execute(
            "SELECT id, objective, repo FROM opportunities WHERE state='open'"
        ).fetchall()
        resolved = 0
        for row in rows:
            if row["repo"] not in repos:
                self.conn.execute(
                    "UPDATE opportunities SET state='resolved' WHERE id=?", (row["id"],)
                )
                resolved += 1
        return resolved

    def observer_due(self, source, interval, ts):
        row = self.conn.execute(
            "SELECT last_run FROM observer_state WHERE source=?", (source,)
        ).fetchone()
        return row is None or int(ts) - int(row["last_run"]) >= int(interval)

    def mark_observed(self, source, ts):
        self.conn.execute(
            "INSERT INTO observer_state(source, last_run) VALUES(?,?) "
            "ON CONFLICT(source) DO UPDATE SET last_run=MAX(observer_state.last_run, excluded.last_run)",
            (source, int(ts)),
        )

    # -- ledger ---------------------------------------------------------
    def ledger(self, day, objective):
        row = self.conn.execute(
            "SELECT jobs, tokens FROM budget_ledger WHERE day=? AND objective=?", (day, objective)
        ).fetchone()
        return {"jobs": int(row["jobs"]) if row else 0, "tokens": int(row["tokens"]) if row else 0}

    def ledger_total(self, day):
        row = self.conn.execute(
            "SELECT COALESCE(SUM(jobs),0) AS jobs, COALESCE(SUM(tokens),0) AS tokens "
            "FROM budget_ledger WHERE day=?",
            (day,),
        ).fetchone()
        return {"jobs": int(row["jobs"]), "tokens": int(row["tokens"])}

    def add_ledger(self, day, objective, jobs=0, tokens=0):
        self.conn.execute(
            "INSERT INTO budget_ledger(day, objective, jobs, tokens) VALUES(?,?,?,?) "
            "ON CONFLICT(day, objective) DO UPDATE SET "
            "jobs=budget_ledger.jobs+excluded.jobs, tokens=budget_ledger.tokens+excluded.tokens",
            (day, objective, jobs, tokens),
        )

    # -- heartbeat and locks -------------------------------------------
    def heartbeat(self, mode, version):
        self.conn.execute(
            "INSERT INTO heartbeat(id, ts, mode, version) VALUES(1,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET ts=excluded.ts, mode=excluded.mode, version=excluded.version",
            (now(), mode, version),
        )

    def last_tick(self):
        row = self.conn.execute("SELECT ts, mode, version FROM heartbeat WHERE id=1").fetchone()
        return _dict(row)

    def acquire_lock(self, name, holder, ttl):
        ts = now()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self.conn.execute("SELECT holder, expires_at FROM locks WHERE name=?", (name,)).fetchone()
            if row is not None and row["holder"] != holder and int(row["expires_at"]) > ts:
                self.conn.execute("ROLLBACK")
                return False
            self.conn.execute(
                "INSERT INTO locks(name, holder, expires_at) VALUES(?,?,?) "
                "ON CONFLICT(name) DO UPDATE SET holder=excluded.holder, expires_at=excluded.expires_at",
                (name, holder, ts + int(ttl)),
            )
            self.conn.execute("COMMIT")
            return True
        except Exception:
            if self.conn.in_transaction:
                self.conn.execute("ROLLBACK")
            raise

    def release_lock(self, name, holder):
        self.conn.execute("DELETE FROM locks WHERE name=? AND holder=?", (name, holder))

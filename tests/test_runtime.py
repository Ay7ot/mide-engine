#!/usr/bin/env python3
"""Tests for the Mide autonomous runtime. Hermetic: temp dirs, fake systemd."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime import brief, cli, config, digest, executor, jobs, observers, policy, tick  # noqa: E402
from runtime import store as storemod  # noqa: E402
from runtime.store import InvalidTransition  # noqa: E402
from runtime.systemd import FakeSystem, unit_name  # noqa: E402

KINDS = set(jobs.KINDS)


def objective(**overrides):
    base = {
        "name": "obj",
        "status": "active",
        "max_level": 1,
        "repos": [],
        "schedule": [],
        "tokens_per_day": 0,
        "jobs_per_day": 0,
    }
    base.update(overrides)
    return base


class RuntimeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mide-runtime-")
        self.env = mock.patch.dict(
            os.environ,
            {
                "MIDE_HOME": ROOT,
                "MIDE_DATA": os.path.join(self.tmp, "data"),
                "MIDE_RUNTIME_HOME": os.path.join(self.tmp, "runtime"),
                "MIDE_RUNTIME_POLICY": os.path.join(self.tmp, "data", "runtime", "policy.json"),
                "MIDE_RUNTIME_UNIT_DIR": os.path.join(self.tmp, "units"),
                "MIDE_SYSTEMCTL": os.path.join(self.tmp, "systemctl"),
            },
        )
        self.env.start()
        config.ensure_dirs()
        with open(os.environ["MIDE_SYSTEMCTL"], "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\nexit 0\n")
        os.chmod(os.environ["MIDE_SYSTEMCTL"], 0o755)
        self.store = storemod.Store(config.db_path())
        self.store.init()
        self.system = FakeSystem()
        self.policy = self.make_policy()
        self.write_policy()

    def tearDown(self):
        self.store.close()
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def make_policy(self, caps=None, objectives=None, mode="run"):
        return policy.validate(
            {
                "version": 1,
                "mode": mode,
                "caps": caps or {},
                "objectives": objectives if objectives is not None else [objective()],
            },
            KINDS,
        )

    def write_policy(self):
        path = config.policy_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.policy, handle)

    def start_job(self, job_id):
        job = self.store.get_job(job_id)
        if job["repo"]:
            worktree = executor.create_workspace(job)
            self.store.set_fields(job_id, worktree=worktree)
        self.store.transition(
            job_id,
            ["queued"],
            "running",
            started_at=storemod.now(),
            heartbeat_at=storemod.now(),
        )
        return self.store.get_job(job_id)

    def age_job(self, job_id, seconds=600):
        ts = storemod.now() - seconds
        self.store.set_fields(job_id, started_at=ts, heartbeat_at=ts)

    # -- init and policy -------------------------------------------------
    def test_init_is_idempotent(self):
        self.assertEqual(cli.main(["init"]), 0)
        self.assertEqual(cli.main(["init"]), 0)
        self.assertTrue(os.path.isfile(config.policy_path()))
        self.assertTrue(self.store.integrity_ok())

    def test_missing_policy_fails_closed(self):
        os.unlink(config.policy_path())
        with self.assertRaises(policy.PolicyError):
            policy.load(config.policy_path(), KINDS)

    def test_unknown_policy_key_rejected(self):
        with self.assertRaises(policy.PolicyError):
            policy.validate({"version": 1, "mode": "run", "caps": {}, "objectives": [], "extra": 1}, KINDS)

    def test_unknown_cap_rejected(self):
        with self.assertRaises(policy.PolicyError):
            self.make_policy(caps={"max_concurrent_jobs": 3})

    def test_bad_level_rejected(self):
        with self.assertRaises(policy.PolicyError):
            self.make_policy(objectives=[objective(max_level=5)])

    def test_relative_repo_rejected(self):
        with self.assertRaises(policy.PolicyError):
            self.make_policy(objectives=[objective(repos=["work/repo"])])

    def test_schedule_kind_must_exist(self):
        with self.assertRaises(policy.PolicyError):
            self.make_policy(objectives=[objective(schedule=[{"kind": "nope", "every_minutes": 5}])])

    # -- store -----------------------------------------------------------
    def test_illegal_transition_raises(self):
        job_id = self.store.enqueue("obj", "fake")
        with self.assertRaises(InvalidTransition):
            self.store.transition(job_id, ["queued"], "succeeded")

    def test_lock_is_exclusive(self):
        self.assertTrue(self.store.acquire_lock("tick", "a", 60))
        self.assertFalse(self.store.acquire_lock("tick", "b", 60))
        self.store.release_lock("tick", "a")
        self.assertTrue(self.store.acquire_lock("tick", "b", 60))

    def test_expired_lock_is_taken_over(self):
        self.store.conn.execute("INSERT INTO locks(name, holder, expires_at) VALUES('tick','old',1)")
        self.assertTrue(self.store.acquire_lock("tick", "new", 60))

    # -- tick ------------------------------------------------------------
    def test_tick_skips_when_locked(self):
        self.store.acquire_lock("tick", "other", 300)
        result = tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(result["skipped"], "locked")
        self.assertEqual(self.system.units, {})

    def test_schedule_enqueues_once_and_launches(self):
        self.policy = self.make_policy(objectives=[objective(schedule=[{"kind": "fake", "every_minutes": 1}])])
        first = tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(len(first["scheduled"]), 1)
        self.assertEqual(len(first["launched"]), 1)
        second = tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(second["scheduled"], [])

    def test_unit_properties_are_capped(self):
        self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        props = self.system.units[unit_name(1)]["props"]
        self.assertEqual(props["MemoryMax"], str(self.policy["caps"]["memory_max_bytes"]))
        self.assertEqual(props["MemorySwapMax"], str(self.policy["caps"]["memory_swap_max_bytes"]))
        self.assertEqual(props["CPUQuota"], "200%")
        self.assertEqual(props["TasksMax"], "512")
        self.assertEqual(props["RuntimeMaxSec"], "2700s")
        self.assertNotIn("IOWeight", props)

    def test_abandoned_job_retries_then_blocks(self):
        job_id = self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "running")
        self.system.finish(unit_name(job_id))
        self.age_job(job_id)
        first = tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(first["abandoned"], [job_id])
        job = self.store.get_job(job_id)
        self.assertEqual(job["attempt"], 2)
        self.assertEqual(job["state"], "running")

        self.system.finish(unit_name(job_id))
        self.age_job(job_id)
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "blocked")

    def test_live_unit_is_not_abandoned(self):
        job_id = self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        self.age_job(job_id)
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "running")

    def test_stuck_verifying_is_recovered(self):
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        self.store.transition(job_id, ["running"], "verifying", started_at=storemod.now())
        self.age_job(job_id)
        result = tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(result["abandoned"], [job_id])
        self.assertEqual(self.store.get_job(job_id)["state"], "running")
        self.assertEqual(self.store.get_job(job_id)["attempt"], 2)

    def test_paused_objective_keeps_jobs_queued(self):
        self.policy = self.make_policy(objectives=[objective(status="paused")])
        job_id = self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "queued")
        self.assertEqual(self.system.units, {})

    def test_cap_maximum_rejected(self):
        with self.assertRaises(policy.PolicyError):
            self.make_policy(caps={"max_runtime_seconds": 999999})

    def test_enqueue_rejects_non_git_repo(self):
        self.assertEqual(
            cli.main(["enqueue", "--objective", "obj", "--kind", "fake", "--repo", self.tmp]),
            1,
        )

    def test_report_rejects_bad_date(self):
        self.assertEqual(cli.main(["report", "--date", "../../escape"]), 1)

    def test_unit_name_validation(self):
        from runtime.systemd import is_valid_unit

        self.assertTrue(is_valid_unit("mide-job-12"))
        self.assertFalse(is_valid_unit("--all"))
        self.assertFalse(is_valid_unit("mide-job-1.service"))

    def test_workspace_escape_is_rejected(self):
        self.assertFalse(executor._inside_workspaces(self.tmp))
        self.assertFalse(executor._inside_workspaces(config.workspaces_dir()))
        self.assertTrue(executor._inside_workspaces(os.path.join(config.workspaces_dir(), "mide-1-repo")))

    def test_artifact_dir_is_cleared_between_attempts(self):
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        artifact_dir = os.path.join(config.artifacts_dir(), str(job_id))
        os.makedirs(artifact_dir, exist_ok=True)
        stale = os.path.join(artifact_dir, "stale.txt")
        with open(stale, "w", encoding="utf-8") as handle:
            handle.write("old\n")
        self.assertEqual(executor.job_run(self.store, self.policy, job_id), 0)
        self.assertFalse(os.path.exists(stale))
        self.assertTrue(os.path.isfile(os.path.join(artifact_dir, "fake.txt")))

    def test_global_level_ceiling_beats_objective_grant(self):
        self.policy = self.make_policy(objectives=[objective(max_level=4)])
        job_id = self.store.enqueue("obj", "fake", level=2)
        tick.run_tick(self.store, self.policy, self.system)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "rejected")
        self.assertEqual(job["error_class"], "level_not_granted")

    def test_per_objective_cap_blocks_second_job(self):
        self.policy = self.make_policy(caps={"max_jobs_per_objective_per_day": 1})
        first = self.store.enqueue("obj", "fake")
        second = self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(first)["state"], "running")
        self.assertEqual(self.store.get_job(second)["state"], "queued")

    def test_unblock_requeues_a_blocked_job(self):
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_FAKE_EXIT": "3"}):
            executor.job_run(self.store, self.policy, job_id)
        self.start_job(job_id)
        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_FAKE_EXIT": "3"}):
            executor.job_run(self.store, self.policy, job_id)
        self.assertEqual(self.store.get_job(job_id)["state"], "blocked")
        self.assertEqual(cli.main(["unblock", str(job_id)]), 0)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "queued")
        self.assertEqual(job["attempt"], 1)

    def test_corrupt_store_is_refused(self):
        path = os.path.join(self.tmp, "bad.db")
        with open(path, "wb") as handle:
            handle.write(b"not a database")
        with self.assertRaises(RuntimeError):
            storemod.Store(path)

    def test_pause_calls_stop_on_the_unit(self):
        fake = os.path.join(self.tmp, "systemctl")
        log = os.path.join(self.tmp, "systemctl.log")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write('#!/bin/sh\necho "$@" >> "%s"\nexit 0\n' % log)
        os.chmod(fake, 0o755)
        job_id = self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        with mock.patch.dict(os.environ, {"MIDE_SYSTEMCTL": fake}):
            self.assertEqual(cli.main(["pause"]), 0)
        self.assertIn("stop", open(log, encoding="utf-8").read())
        self.assertEqual(self.store.get_job(job_id)["state"], "queued")

    def test_status_includes_utc_day(self):
        store = cli._open(init=False)
        try:
            data = cli._status(store, self.policy)
        finally:
            store.close()
        self.assertEqual(data["day"], storemod.utc_day())

    def make_repo(self, name="repo"):
        repo = os.path.join(self.tmp, name)
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q", repo], check=True)
        with open(os.path.join(repo, "README.md"), "w", encoding="utf-8") as handle:
            handle.write("hello\n")
        subprocess.run(["git", "-C", repo, "add", "."], check=True)
        subprocess.run(
            ["git", "-C", repo, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-qm", "init"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", repo, "remote", "add", "origin", "https://github.com/example/repo.git"],
            check=True,
        )
        return repo

    def test_repo_job_retry_recreates_worktree(self):
        repo = self.make_repo("retry-repo")
        job_id = self.store.enqueue("obj", "fake", repo=repo)
        tick.run_tick(self.store, self.policy, self.system)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "running")
        self.assertTrue(os.path.isdir(job["worktree"]))
        self.system.finish(unit_name(job_id))

        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_FAKE_EXIT": "3"}):
            self.assertEqual(executor.job_run(self.store, self.policy, job_id), 1)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "queued")
        self.assertIsNone(job["worktree"])

        tick.run_tick(self.store, self.policy, self.system)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "running")
        self.assertTrue(os.path.isdir(job["worktree"]))
        self.assertEqual(executor.job_run(self.store, self.policy, job_id), 0)
        self.assertEqual(self.store.get_job(job_id)["state"], "succeeded")

    def test_backpressure_blocks_admission(self):
        guard = os.path.join(self.tmp, "guard-status")
        with open(guard, "w", encoding="utf-8") as handle:
            handle.write("2026-12-10T00:00:00Z load=4 agent_mem=15GiB agent_swap=4096MiB\n")
        job_id = self.store.enqueue("obj", "fake")
        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_GUARD_STATUS": guard}):
            tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "queued")
        self.assertEqual(self.system.units, {})

    def test_unknown_unit_state_is_not_abandoned(self):
        class UnknownSystem:
            def run_unit(self, *args, **kwargs):
                raise AssertionError("no launch expected")

            def is_active(self, unit):
                return None

            def stop_unit(self, unit):
                pass

        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        self.age_job(job_id)
        tick.run_tick(self.store, self.policy, UnknownSystem())
        self.assertEqual(self.store.get_job(job_id)["state"], "running")

    def test_unblock_refuses_an_active_unit(self):
        fake = os.path.join(self.tmp, "systemctl-active")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\necho active\nexit 0\n")
        os.chmod(fake, 0o755)
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        self.store.transition(job_id, ["running"], "failed", ended_at=storemod.now(), error_class="x", verdict="failed")
        self.store.transition(job_id, ["failed"], "blocked")
        with mock.patch.dict(os.environ, {"MIDE_SYSTEMCTL": fake}):
            self.assertEqual(cli.main(["unblock", str(job_id)]), 1)
        self.assertEqual(self.store.get_job(job_id)["state"], "blocked")

    def test_status_does_not_create_a_store(self):
        absent = os.path.join(self.tmp, "absent-runtime")
        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_HOME": absent}):
            self.assertEqual(cli.main(["status"]), 1)
        self.assertFalse(os.path.exists(absent))

    def test_debug_env_is_forwarded_to_units(self):
        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_FAKE_EXIT": "7"}):
            env = executor._env()
        self.assertEqual(env["MIDE_RUNTIME_FAKE_EXIT"], "7")
        self.assertIn("MIDE_DATA", env)

    def test_artifact_symlink_is_refused(self):
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        artifact_dir = os.path.join(config.artifacts_dir(), str(job_id))
        os.makedirs(artifact_dir, exist_ok=True)
        target = os.path.join(self.tmp, "target")
        os.makedirs(target, exist_ok=True)
        os.rmdir(artifact_dir)
        os.symlink(target, artifact_dir)
        self.assertEqual(executor.job_run(self.store, self.policy, job_id), 1)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "queued")
        self.assertEqual(job["error_class"], "bad_artifact_dir")

    def test_schema_migrates_v1_to_v2(self):
        path = os.path.join(self.tmp, "migrate.db")
        first = storemod.Store(path)
        first.init()
        first.conn.execute("DROP TABLE opportunities")
        first.conn.execute("DROP TABLE observer_state")
        first.conn.execute("UPDATE meta SET value='1' WHERE key='schema_version'")
        first.close()
        second = storemod.Store(path)
        second.init()
        version = second.conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0]
        self.assertEqual(version, "2")
        tables = {
            row[0]
            for row in second.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        self.assertIn("opportunities", tables)
        self.assertIn("observer_state", tables)
        second.close()

    def test_migration_preserves_rows(self):
        path = os.path.join(self.tmp, "migrate-rows.db")
        first = storemod.Store(path)
        first.init()
        job_id = first.enqueue("obj", "fake")
        first.conn.execute("UPDATE meta SET value='1' WHERE key='schema_version'")
        first.conn.execute("DROP TABLE opportunities")
        first.conn.execute("DROP TABLE observer_state")
        first.close()
        second = storemod.Store(path)
        second.init()
        self.assertIsNotNone(second.get_job(job_id))
        version = second.conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0]
        self.assertEqual(version, "2")
        second.close()

    def test_newer_schema_is_refused(self):
        self.store.conn.execute("UPDATE meta SET value='99' WHERE key='schema_version'")
        with self.assertRaises(RuntimeError):
            storemod.Store(config.db_path()).init()

    def test_opportunity_dedupe(self):
        first = self.store.upsert_opportunity("obj", "/repo", "ci-red", "fp-1", "one", "", 10.0)
        second = self.store.upsert_opportunity("obj", "/repo", "ci-red", "fp-1", "two", "", 12.0)
        self.assertEqual(first, second)
        rows = self.store.list_opportunities()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "two")
        self.assertEqual(rows[0]["score"], 12.0)

    def test_dismissed_opportunity_stays_dismissed(self):
        opp_id = self.store.upsert_opportunity("obj", "/repo", "ci-red", "fp-2", "one", "", 10.0)
        self.assertEqual(self.store.dismiss_opportunity(opp_id), 1)
        self.store.upsert_opportunity("obj", "/repo", "ci-red", "fp-2", "one", "", 10.0)
        self.assertEqual(self.store.list_opportunities(states=("open", "dismissed", "resolved"))[0]["state"], "dismissed")

    def test_resolved_opportunity_reopens(self):
        opp_id = self.store.upsert_opportunity("obj", "/repo", "ci-red", "fp-3", "one", "", 10.0)
        self.store.conn.execute("UPDATE opportunities SET state='resolved' WHERE id=?", (opp_id,))
        self.store.upsert_opportunity("obj", "/repo", "ci-red", "fp-3", "one", "", 10.0)
        self.assertEqual(self.store.list_opportunities()[0]["state"], "open")

    def test_bulk_dismiss(self):
        for number in (1, 2):
            self.store.upsert_opportunity(
                "obj", "/repo/x", "pr-conflict", "bulk-%d" % number, "t", "", 8.1
            )
        self.assertEqual(self.store.dismiss_matching("/repo/x", "pr-conflict"), 2)
        self.assertEqual(self.store.count_open_opportunities(), 0)

    def test_md_strips_newlines(self):
        self.assertNotIn("\n", digest._md("x\n## Needs attention"))
        self.assertNotIn("\u202e", digest._md("x\u202ey"))
        self.assertNotIn("\u2066", digest._md("x\u2066y"))
        self.assertNotIn("\u00ad", digest._md("x\u00ady"))

    def test_git_observer_rejects_non_repo(self):
        self.policy = self.make_policy(objectives=[objective(repos=[self.tmp])])
        result = observers.observe(self.store, self.policy, storemod.now(), force=True, gh_bin="false")
        self.assertTrue(result["errors"])
        sources = {error["source"] for error in result["errors"]}
        self.assertTrue(any(source.startswith("git:") for source in sources))
        self.assertTrue(any(source.startswith("github:") for source in sources))
        self.assertGreaterEqual(self.store.count_events("observer.error", 0), 1)

    def test_github_observer_rejects_non_github_remote(self):
        repo = self.make_repo("gitlab-repo")
        subprocess.run(
            ["git", "-C", repo, "remote", "set-url", "origin", "https://gitlab.com/x/y.git"], check=True
        )
        with self.assertRaises(RuntimeError):
            observers.observe_github(repo, gh_bin="false")

    def test_resolve_inactive(self):
        self.store.upsert_opportunity("gone", "/old/repo", "ci-red", "orphan-1", "t", "", 1.0)
        self.assertEqual(self.store.resolve_inactive({"/repo/x"}), 1)
        self.assertEqual(
            self.store.list_opportunities(states=("resolved",))[0]["state"], "resolved"
        )

    def test_shared_repo_is_not_resolved(self):
        self.store.upsert_opportunity("a", "/repo/shared", "ci-red", "shared-1", "t", "", 1.0)
        self.assertEqual(self.store.resolve_inactive({"/repo/shared"}), 0)
        self.assertEqual(self.store.list_opportunities()[0]["state"], "open")

    def test_stale_opportunity_resolves(self):
        opp_id = self.store.upsert_opportunity("obj", "/repo", "ci-red", "fp-4", "one", "", 10.0)
        self.store.conn.execute("UPDATE opportunities SET last_seen=? WHERE id=?", (storemod.now() - 100000, opp_id))
        self.assertEqual(self.store.resolve_stale("/repo", ("ci-red",), set(), storemod.now()), 1)
        self.assertEqual(self.store.list_opportunities(states=("open", "dismissed", "resolved"))[0]["state"], "resolved")

    def test_observer_interval(self):
        self.assertTrue(self.store.observer_due("git:/repo", 120, 1000))
        self.store.mark_observed("git:/repo", 1000)
        self.assertFalse(self.store.observer_due("git:/repo", 120, 1100))
        self.assertTrue(self.store.observer_due("git:/repo", 120, 1121))

    def test_git_observer_reports_dirty_tree(self):
        repo = self.make_repo("dirty-repo")
        self.assertEqual(observers.observe_git(repo), [])
        with open(os.path.join(repo, "new.txt"), "w", encoding="utf-8") as handle:
            handle.write("x\n")
        kinds = {finding["kind"] for finding in observers.observe_git(repo)}
        self.assertIn("dirty-tree", kinds)

    def test_github_observer_parses_findings(self):
        repo = self.make_repo("gh-repo")
        fake = os.path.join(self.tmp, "gh")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write(
                "#!/bin/sh\n"
                'case "$1 $2" in\n'
                '  "repo view") echo \'{"nameWithOwner":"o/r","defaultBranchRef":{"name":"main"}}\' ;;\n'
                '  "run list") echo \'[{"conclusion":"failure","headSha":"abc123","createdAt":"2026-12-10T00:00:00Z","url":"https://x"}]\' ;;\n'
                '  "pr list") echo \'[{"number":7,"title":"t","isDraft":false,"reviewDecision":"REVIEW_REQUIRED","mergeable":"CONFLICTING","createdAt":"2026-12-01T00:00:00Z","url":"https://y"}]\' ;;\n'
                "  *) echo '{}' ;;\n"
                "esac\n"
            )
        os.chmod(fake, 0o755)
        findings, truncated = observers.observe_github(repo, gh_bin=fake)
        kinds = {finding["kind"] for finding in findings}
        self.assertEqual(kinds, {"ci-red", "pr-conflict", "pr-waiting"})
        self.assertFalse(truncated)

    def test_github_observer_does_not_echo_credentials(self):
        repo = self.make_repo("token-repo")
        subprocess.run(
            ["git", "-C", repo, "remote", "set-url", "origin", "https://ghp_secret@gitlab.com/o/r.git"],
            check=True,
        )
        with self.assertRaises(RuntimeError) as caught:
            observers.observe_github(repo, gh_bin="false")
        self.assertNotIn("ghp_secret", str(caught.exception))
        self.policy = self.make_policy(objectives=[objective(repos=[repo])])
        result = observers.observe(self.store, self.policy, storemod.now(), force=True, gh_bin="false")
        self.assertNotIn("ghp_secret", json.dumps(result))
        self.assertNotIn("ghp_secret", json.dumps(self.store.list_events()))

    def test_failed_observer_does_not_resolve(self):
        repo = self.make_repo("blind-repo")
        opp_id = self.store.upsert_opportunity("obj", repo, "ci-red", "blind-1", "t", "", 1.0)
        self.store.conn.execute(
            "UPDATE opportunities SET last_seen=? WHERE id=?", (storemod.now() - 100000, opp_id)
        )
        self.policy = self.make_policy(objectives=[objective(repos=[repo])])
        result = observers.observe(self.store, self.policy, storemod.now(), force=True, gh_bin="false")
        self.assertTrue(result["errors"])
        self.assertEqual(self.store.list_opportunities()[0]["state"], "open")

    def test_partial_gh_failure_raises(self):
        repo = self.make_repo("partial-gh")
        fake = os.path.join(self.tmp, "gh-partial")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write(
                "#!/bin/sh\n"
                'case "$1 $2" in\n'
                '  "repo view") echo \'{"nameWithOwner":"o/r","defaultBranchRef":{"name":"main"}}\' ;;\n'
                '  "run list") echo \'[]\' ;;\n'
                '  "pr list") exit 1 ;;\n'
                "esac\n"
            )
        os.chmod(fake, 0o755)
        with self.assertRaises(RuntimeError):
            observers.observe_github(repo, gh_bin=fake)

    def test_truncated_pr_page_is_flagged(self):
        repo = self.make_repo("many-prs")
        fake = os.path.join(self.tmp, "gh-many")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write(
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "cmd = sys.argv[1:3]\n"
                "if cmd == ['repo', 'view']:\n"
                "    print(json.dumps({'nameWithOwner': 'o/r', 'defaultBranchRef': {'name': 'main'}}))\n"
                "elif cmd == ['run', 'list']:\n"
                "    print('[]')\n"
                "elif cmd == ['pr', 'list']:\n"
                "    prs = [{'number': i, 'title': 't', 'isDraft': True, 'reviewDecision': '', 'mergeable': 'UNKNOWN', 'createdAt': '2026-12-01T00:00:00Z', 'url': ''} for i in range(100)]\n"
                "    print(json.dumps(prs))\n"
                "else:\n"
                "    print('{}')\n"
            )
        os.chmod(fake, 0o755)
        findings, truncated = observers.observe_github(repo, gh_bin=fake)
        self.assertTrue(truncated)
        self.assertEqual(findings, [])

    def test_mark_observed_keeps_the_maximum(self):
        self.store.mark_observed("s", 1000)
        self.store.mark_observed("s", 500)
        row = self.store.conn.execute(
            "SELECT last_run FROM observer_state WHERE source='s'"
        ).fetchone()
        self.assertEqual(row[0], 1000)

    def test_observe_budget_zero(self):
        self.policy = self.make_policy(objectives=[objective(repos=[self.tmp])])
        result = observers.observe(self.store, self.policy, storemod.now(), force=True, budget_seconds=0)
        self.assertTrue(result["errors"])

    def test_observer_error_is_recorded(self):
        repo = self.make_repo("gh-error")
        fake = os.path.join(self.tmp, "gh-fail")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\nexit 1\n")
        os.chmod(fake, 0o755)
        self.policy = self.make_policy(objectives=[objective(repos=[repo])])
        result = observers.observe(self.store, self.policy, storemod.now(), force=True, gh_bin=fake)
        self.assertTrue(result["errors"])
        self.assertGreaterEqual(self.store.count_events("observer.error", 0), 1)

    def test_pause_race_launch_refuses(self):
        job_id = self.store.enqueue("obj", "fake")
        with open(config.pause_flag(), "w", encoding="utf-8") as handle:
            handle.write("paused\n")
        self.assertFalse(executor.launch(self.store, self.policy, self.system, self.store.get_job(job_id)))
        self.assertEqual(self.store.get_job(job_id)["state"], "queued")

    def test_digest_lists_opportunities(self):
        self.store.upsert_opportunity("obj", "/repo/x", "ci-red", "fp-5", "CI failing on main", "", 14.4)
        text = digest.render(self.store)
        self.assertIn("Needs attention", text)
        self.assertIn("CI failing on main", text)

    def test_digest_groups_opportunities(self):
        for number in (1, 2):
            self.store.upsert_opportunity(
                "obj", "/repo/x", "pr-conflict", "fp-c%d" % number, "PR #%d has conflicts" % number, "", 8.1
            )
        text = digest.render(self.store)
        self.assertIn("2 conflicting PRs", text)

    def test_ci_red_uses_latest_completed_run(self):
        repo = self.make_repo("ci-repo")
        fake = os.path.join(self.tmp, "gh-ci")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write(
                "#!/bin/sh\n"
                'case "$1 $2" in\n'
                '  "repo view") echo \'{"nameWithOwner":"o/r","defaultBranchRef":{"name":"main"}}\' ;;\n'
                '  "run list") echo \'[{"conclusion":"","headSha":"aaa","createdAt":"2026-12-10T00:00:00Z","url":"u1"},{"conclusion":"failure","headSha":"bbb","createdAt":"2026-12-09T00:00:00Z","url":"u2"}]\' ;;\n'
                '  "pr list") echo \'[]\' ;;\n'
                "esac\n"
            )
        os.chmod(fake, 0o755)
        findings, _ = observers.observe_github(repo, gh_bin=fake)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "ci-red")
        self.assertIn("bbb", findings[0]["fingerprint"])

    def test_observe_budget_is_a_hard_bound(self):
        repo = self.make_repo("slow-repo")
        fake = os.path.join(self.tmp, "gh-slow")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\nsleep 10\necho '{}'\n")
        os.chmod(fake, 0o755)
        self.policy = self.make_policy(objectives=[objective(repos=[repo])])
        started = time.time()
        result = observers.observe(
            self.store, self.policy, storemod.now(), force=True, gh_bin=fake, budget_seconds=1
        )
        elapsed = time.time() - started
        self.assertTrue(result["errors"])
        self.assertLess(elapsed, 5.0)

    def test_cli_observe_and_dismiss(self):
        self.assertEqual(cli.main(["observe", "--force"]), 0)
        opp_id = self.store.upsert_opportunity("obj", "/repo/x", "ci-red", "cli-1", "t", "", 1.0)
        self.assertEqual(cli.main(["dismiss", str(opp_id)]), 0)
        self.assertEqual(cli.main(["dismiss", "99999"]), 1)

    def test_brief_empty(self):
        text = brief.render_brief(self.store, self.policy)
        self.assertIn("MIDE", text)
        self.assertIn("running", text)
        self.assertIn("Needs you: nothing.", text)

    def test_brief_includes_blocked_jobs(self):
        job_id = self.store.enqueue("obj", "fake")
        self.store.transition(job_id, ["queued"], "running", started_at=storemod.now())
        self.store.transition(
            job_id, ["running"], "failed", ended_at=storemod.now(), error_class="x", verdict="failed", summary="boom"
        )
        self.store.transition(job_id, ["failed"], "blocked")
        text = brief.render_brief(self.store, self.policy)
        self.assertIn("blocked job", text)
        self.assertIn("boom", text)

    def test_brief_next_waits_for_open_job(self):
        self.policy = self.make_policy(
            objectives=[objective(schedule=[{"kind": "fake", "every_minutes": 90}])]
        )
        self.store.enqueue("obj", "fake")
        self.assertIn("waiting for open job", brief.render_brief(self.store, self.policy))

    def test_brief_reports_more_groups(self):
        for index, kind in enumerate(("ci-red", "pr-conflict", "pr-waiting", "dirty-tree")):
            self.store.upsert_opportunity(
                "obj", "/repo/%d" % index, kind, "more-%d" % index, "t", "", 1.0 + index
            )
        self.assertIn("+1 more group", brief.render_brief(self.store, self.policy))

    def test_brief_lists_opportunity(self):
        self.store.upsert_opportunity(
            "obj", "/repo/x", "pr-conflict", "brief-1", "PR #1 has conflicts", "", 8.1
        )
        text = brief.render_brief(self.store, self.policy)
        self.assertIn("Needs you:", text)
        self.assertIn("PR #1 has conflicts", text)

    def test_brief_uses_human_labels(self):
        for number in (1, 2):
            self.store.upsert_opportunity(
                "obj", "/repo/x", "pr-conflict", "brief-label-%d" % number, "t", "", 8.1
            )
        self.assertIn("2 conflicting PRs", brief.render_brief(self.store, self.policy))

    def test_brief_written_on_tick(self):
        tick.run_tick(self.store, self.policy, self.system)
        path = os.path.join(config.reports_dir(), "latest-brief.md")
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as handle:
            self.assertIn("MIDE", handle.read())

    def test_brief_paused(self):
        with open(config.pause_flag(), "w", encoding="utf-8") as handle:
            handle.write("paused\n")
        self.assertIn("paused", brief.render_brief(self.store, self.policy))

    def test_cli_brief(self):
        self.assertEqual(cli.main(["brief"]), 0)
        self.assertEqual(cli.main(["brief", "--json"]), 0)

    def test_brief_next_due_when_never_run(self):
        self.policy = self.make_policy(
            objectives=[objective(schedule=[{"kind": "fake", "every_minutes": 90}])]
        )
        self.assertIn("due now", brief.render_brief(self.store, self.policy))

    def test_brief_sanitizes_title(self):
        self.store.upsert_opportunity(
            "obj", "/repo/x", "pr-conflict", "nl-1", "first\nSecond: injected", "", 8.1
        )
        text = brief.render_brief(self.store, self.policy)
        self.assertIn("first Second: injected", text)
        self.assertNotIn("\nSecond", text)
        self.assertNotIn("\u2028", brief._one_line("a\u2028b"))
        self.assertNotIn("\u00ad", brief._one_line("a\u00adb"))

    def test_paused_tick_writes_brief(self):
        with open(config.pause_flag(), "w", encoding="utf-8") as handle:
            handle.write("paused\n")
        tick.run_tick(self.store, self.policy, self.system)
        path = os.path.join(config.reports_dir(), "latest-brief.md")
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as handle:
            self.assertIn("paused", handle.read())

    def test_opportunity_groups_limit(self):
        for index, kind in enumerate(("ci-red", "pr-conflict", "pr-waiting", "dirty-tree")):
            self.store.upsert_opportunity(
                "obj", "/repo/%d" % index, kind, "group-%d" % index, "t", "", 1.0 + index
            )
        groups = self.store.opportunity_groups(3)
        self.assertEqual(len(groups), 3)
        self.assertGreaterEqual(groups[0]["score"], groups[1]["score"])

    def test_pause_blocks_new_work(self):
        with open(config.pause_flag(), "w", encoding="utf-8") as handle:
            handle.write("paused\n")
        self.store.enqueue("obj", "fake")
        result = tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(result["mode"], "paused")
        self.assertEqual(self.system.units, {})

    def test_daily_job_cap_blocks_admission(self):
        self.policy = self.make_policy(caps={"max_jobs_per_day": 1})
        self.store.add_ledger(storemod.utc_day(), "obj", jobs=1)
        job_id = self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "queued")
        self.assertEqual(self.system.units, {})

    def test_level_not_granted_is_rejected(self):
        self.policy = self.make_policy(objectives=[objective(max_level=0)])
        job_id = self.store.enqueue("obj", "fake", level=2)
        tick.run_tick(self.store, self.policy, self.system)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "rejected")
        self.assertEqual(job["error_class"], "level_not_granted")

    # -- execution -------------------------------------------------------
    def test_fake_job_succeeds_with_artifact(self):
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        self.assertEqual(executor.job_run(self.store, self.policy, job_id), 0)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "succeeded")
        self.assertTrue(os.path.isfile(os.path.join(job["artifact_dir"], "fake.txt")))
        self.assertTrue(os.path.isfile(os.path.join(job["artifact_dir"], "verdict.md")))

    def test_fake_job_failure_retries_then_blocks(self):
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_FAKE_EXIT": "3"}):
            self.assertEqual(executor.job_run(self.store, self.policy, job_id), 1)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "queued")
        self.assertEqual(job["attempt"], 2)
        self.assertEqual(job["exit_code"], 3)

        self.start_job(job_id)
        with mock.patch.dict(os.environ, {"MIDE_RUNTIME_FAKE_EXIT": "3"}):
            self.assertEqual(executor.job_run(self.store, self.policy, job_id), 1)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "blocked")
        self.assertEqual(job["attempt"], 2)

    def test_launch_failure_retries_then_blocks(self):
        job_id = self.store.enqueue("obj", "fake")
        self.system.run_unit(unit_name(job_id), ["/bin/true"], self.tmp, {}, {})
        tick.run_tick(self.store, self.policy, self.system)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "queued")
        self.assertEqual(job["attempt"], 2)
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "blocked")

    def test_job_run_refuses_wrong_state(self):
        job_id = self.store.enqueue("obj", "fake")
        self.assertEqual(executor.job_run(self.store, self.policy, job_id), 2)

    def test_health_snapshot_in_a_real_worktree(self):
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q", repo], check=True)
        with open(os.path.join(repo, "README.md"), "w", encoding="utf-8") as handle:
            handle.write("hello\n")
        subprocess.run(["git", "-C", repo, "add", "."], check=True)
        subprocess.run(
            ["git", "-C", repo, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-qm", "init"],
            check=True,
        )
        job_id = self.store.enqueue("obj", "health-snapshot", repo=repo)
        job = self.start_job(job_id)
        self.assertTrue(job["worktree"].startswith(config.workspaces_dir()))
        worktree = job["worktree"]
        self.assertEqual(executor.job_run(self.store, self.policy, job_id), 0)
        job = self.store.get_job(job_id)
        self.assertEqual(job["state"], "succeeded")
        snapshot = json.load(open(os.path.join(job["artifact_dir"], "snapshot.json"), encoding="utf-8"))
        self.assertTrue(snapshot["git"]["head"]["stdout"])
        self.assertEqual(snapshot["git"]["status"]["stdout"], "")
        self.assertFalse(os.path.exists(worktree))

    # -- digest and status ----------------------------------------------
    def test_digest_reports_states(self):
        job_id = self.store.enqueue("obj", "fake")
        self.start_job(job_id)
        executor.job_run(self.store, self.policy, job_id)
        text = digest.render(self.store)
        self.assertIn("succeeded", text)
        self.assertIn("job %s" % job_id, text)

    def test_status_json_via_entry_script(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "scripts", "mide_runtime.py"), "status", "--json"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=dict(os.environ),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["version"], "0.1.0")
        self.assertIn("mode", data)
        self.assertIn("last_tick_age_seconds", data)

    def test_scripts_mide_dispatches_runtime(self):
        proc = subprocess.run(
            ["bash", os.path.join(ROOT, "scripts", "mide"), "runtime", "status", "--json"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=dict(os.environ),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("mode", json.loads(proc.stdout))

    def test_enqueue_rejects_unknown_objective(self):
        self.assertEqual(cli.main(["enqueue", "--objective", "nope", "--kind", "fake"]), 1)

    # -- pause and units -------------------------------------------------
    def test_pause_stops_running_job_and_resume_clears(self):
        job_id = self.store.enqueue("obj", "fake")
        tick.run_tick(self.store, self.policy, self.system)
        self.assertEqual(self.store.get_job(job_id)["state"], "running")
        self.assertEqual(cli.main(["pause"]), 0)
        self.assertTrue(os.path.exists(config.pause_flag()))
        self.assertEqual(self.store.get_job(job_id)["state"], "queued")
        self.assertEqual(cli.main(["resume"]), 0)
        self.assertFalse(os.path.exists(config.pause_flag()))

    def test_install_and_uninstall_are_idempotent(self):
        fake = os.path.join(self.tmp, "systemctl")
        log = os.path.join(self.tmp, "systemctl.log")
        with open(fake, "w", encoding="utf-8") as handle:
            handle.write('#!/bin/sh\necho "$@" >> "%s"\nexit 0\n' % log)
        os.chmod(fake, 0o755)
        self.assertEqual(cli.main(["install"]), 0)
        self.assertEqual(cli.main(["install"]), 0)
        timer = os.path.join(config.unit_dir(), "mide-runtime.timer")
        service = os.path.join(config.unit_dir(), "mide-runtime.service")
        self.assertTrue(os.path.isfile(timer))
        self.assertTrue(os.path.isfile(service))
        text = open(timer, encoding="utf-8").read()
        self.assertIn("OnCalendar=*:0/2", text)
        self.assertIn("AccuracySec=1s", text)
        self.assertIn("Persistent=true", text)
        self.assertEqual(cli.main(["uninstall"]), 0)
        self.assertFalse(os.path.exists(timer))
        self.assertFalse(os.path.exists(service))

    def test_install_refuses_unowned_file(self):
        os.makedirs(config.unit_dir(), exist_ok=True)
        timer = os.path.join(config.unit_dir(), "mide-runtime.timer")
        with open(timer, "w", encoding="utf-8") as handle:
            handle.write("[Timer]\nOnCalendar=daily\n")
        self.assertEqual(cli.main(["install"]), 1)
        self.assertIn("OnCalendar=daily", open(timer, encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main(verbosity=2)

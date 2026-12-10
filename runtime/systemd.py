"""systemd adapter.

Real units are transient user units: one per job, with their own cgroup caps.
A fake implementation drives the tests without systemd.
"""
from __future__ import annotations

import os
import re
import shlex
import subprocess

UNIT_PATTERN = re.compile(r"^mide-job-[0-9]+$")


def unit_name(job_id):
    return "mide-job-%s" % job_id


def is_valid_unit(name):
    return bool(name) and bool(UNIT_PATTERN.match(name))


class RealSystem:
    def __init__(self, runner="systemd-run", ctl="systemctl"):
        self.runner = runner
        self.ctl = ctl

    def run_unit(self, unit, argv, cwd, env, props):
        cmd = [
            self.runner,
            "--user",
            "--unit=%s" % unit,
            "--collect",
            "--quiet",
            "--working-directory=%s" % cwd,
        ]
        for key, value in props.items():
            cmd.append("--property=%s=%s" % (key, value))
        for key, value in env.items():
            cmd.append("--setenv=%s=%s" % (key, value))
        cmd.append("--")
        cmd.extend(argv)
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def is_active(self, unit):
        try:
            proc = subprocess.run(
                [self.ctl, "--user", "is-active", "--", unit],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
        except OSError:
            return False
        return proc.stdout.strip() == "active"

    def stop_unit(self, unit):
        try:
            subprocess.run(
                [self.ctl, "--user", "stop", "--", unit],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass


class FakeSystem:
    def __init__(self):
        self.units = {}

    def run_unit(self, unit, argv, cwd, env, props):
        existing = self.units.get(unit)
        if existing is not None and existing.get("active"):
            raise RuntimeError("unit already exists: %s" % unit)
        self.units[unit] = {
            "argv": list(argv),
            "cwd": cwd,
            "env": dict(env),
            "props": dict(props),
            "active": True,
        }

    def is_active(self, unit):
        return bool(self.units.get(unit, {}).get("active"))

    def stop_unit(self, unit):
        if unit in self.units:
            self.units[unit]["active"] = False

    def finish(self, unit):
        self.units[unit]["active"] = False


def systemctl(args):
    """Run systemctl --user. MIDE_SYSTEMCTL overrides the binary for tests."""
    binary = os.environ.get("MIDE_SYSTEMCTL") or "systemctl"
    cmd = [binary, "--user"] + list(args)
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def describe(cmd):
    return " ".join(shlex.quote(part) for part in cmd)

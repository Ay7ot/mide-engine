"""Paths and environment for the runtime.

Every path is absolute. The runtime store is machine-local and deliberately
outside the synced data directory; only the policy file lives with the data so
it survives a machine reset.
"""
from __future__ import annotations

import os


def _env_abs(name, default):
    value = os.environ.get(name) or default
    if not os.path.isabs(value):
        raise RuntimeError("%s must be an absolute path: %s" % (name, value))
    return os.path.abspath(value)


def mide_home():
    default = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return _env_abs("MIDE_HOME", default)


def data_home():
    return _env_abs("MIDE_DATA", os.path.join(os.path.expanduser("~"), "Mide", "data"))


def runtime_home():
    return _env_abs("MIDE_RUNTIME_HOME", os.path.join(os.path.expanduser("~"), ".mide", "runtime"))


def db_path():
    return os.path.join(runtime_home(), "runtime.db")


def artifacts_dir():
    return os.path.join(runtime_home(), "artifacts")


def logs_dir():
    return os.path.join(runtime_home(), "logs")


def reports_dir():
    return os.path.join(runtime_home(), "reports")


def workspaces_dir():
    return os.path.join(runtime_home(), "workspaces")


def pause_flag():
    return os.path.join(runtime_home(), "PAUSE")


def policy_path():
    override = os.environ.get("MIDE_RUNTIME_POLICY")
    if override:
        return os.path.abspath(override)
    return os.path.join(data_home(), "runtime", "policy.json")


def unit_dir():
    override = os.environ.get("MIDE_RUNTIME_UNIT_DIR")
    if override:
        return os.path.abspath(override)
    return os.path.join(os.path.expanduser("~"), ".config", "systemd", "user")


def entry_script():
    return os.path.join(mide_home(), "scripts", "mide_runtime.py")


def ensure_dirs():
    for path in (
        runtime_home(),
        artifacts_dir(),
        logs_dir(),
        reports_dir(),
        workspaces_dir(),
    ):
        os.makedirs(path, exist_ok=True)
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass

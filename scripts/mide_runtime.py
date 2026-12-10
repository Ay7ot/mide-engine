#!/usr/bin/env python3
"""Entry point for the Mide autonomous runtime."""
import os
import sys

os.umask(0o077)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())

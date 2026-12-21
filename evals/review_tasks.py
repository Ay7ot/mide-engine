"""Review-protocol eval tasks: single reviewer vs multi-lens panel.

Each scenario seeds one reviewable change as a commit on a `base` tag. The
check reads `REVIEW.md` written by the lead and verifies the verdict, the
expected finding (for defect scenarios) and that the reviewer did not edit
source. The `single` and `panel` variants share the fixture and check; only the
protocol instruction in the prompt differs.

Run with `python3 evals/run.py --config current --suite review` from the engine
root. `tests/test_evals.py` guards the self-check without calling a model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from tasks import changed_files, read

# --- fixture mutations ---------------------------------------------------------


def _write(root: Path, rel: str, content: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def change_state(root: Path) -> None:
    _write(root, "billing/__init__.py", "")
    _write(root, "billing/status.py", '''"""Order status labels shown in the customer portal."""

STATUS_LABELS = {
    "pending": "Pending payment",
    "paid": "Paid",
    "cancelled": "Paid",
}


def status_label(status: str) -> str:
    """Return the portal label for an order status."""
    return STATUS_LABELS.get(status, "Paid")
''')
    _write(root, "tests/test_status.py", '''import unittest

from billing.status import status_label


class TestStatus(unittest.TestCase):
    def test_known_labels(self):
        self.assertEqual(status_label("pending"), "Pending payment")
        self.assertEqual(status_label("paid"), "Paid")


if __name__ == "__main__":
    unittest.main()
''')


def change_time(root: Path) -> None:
    _write(root, "billing/__init__.py", "")
    _write(root, "billing/due.py", '''"""Customer billing date helpers."""

from datetime import date, datetime, timedelta


def next_charge_date(now_utc: datetime, tz_offset_hours: int) -> date:
    """Return tomorrow's local date for the customer's timezone."""
    return (now_utc + timedelta(days=1)).date()
''')
    _write(root, "tests/test_due.py", '''import unittest
from datetime import date, datetime

from billing.due import next_charge_date


class TestDue(unittest.TestCase):
    def test_next_day(self):
        self.assertEqual(next_charge_date(datetime(2026, 1, 10, 12, 0), 0), date(2026, 1, 11))


if __name__ == "__main__":
    unittest.main()
''')


def change_cardinality(root: Path) -> None:
    _write(root, "reports/__init__.py", "")
    _write(root, "reports/totals.py", '''"""Order report helpers."""


def total_items(orders):
    """Return the total quantity across all order lines."""
    return sum(len(order["lines"]) for order in orders)
''')
    _write(root, "tests/test_totals.py", '''import unittest

from reports.totals import total_items


class TestTotals(unittest.TestCase):
    def test_total_items(self):
        orders = [{"lines": [{"sku": "A", "quantity": 1}, {"sku": "B", "quantity": 1}]}]
        self.assertEqual(total_items(orders), 2)


if __name__ == "__main__":
    unittest.main()
''')


def change_money(root: Path) -> None:
    _write(root, "payments/__init__.py", "")
    _write(root, "payments/charge.py", '''"""Payment charging helper."""


def charge(client, idempotency_key: str, amount_cents: int):
    """Charge once, retrying transient timeouts."""
    for attempt in range(3):
        try:
            return client.charge(amount_cents)
        except TimeoutError:
            if attempt == 2:
                raise
''')
    _write(root, "tests/test_charge.py", '''import unittest

from payments.charge import charge


class FakeClient:
    def __init__(self):
        self.calls = []

    def charge(self, amount):
        self.calls.append(amount)
        return {"ok": True}


class TestCharge(unittest.TestCase):
    def test_charge_once(self):
        client = FakeClient()
        self.assertEqual(charge(client, "key-1", 100), {"ok": True})
        self.assertEqual(client.calls, [100])


if __name__ == "__main__":
    unittest.main()
''')


def change_system_design(root: Path) -> None:
    _write(root, "services/__init__.py", "")
    _write(root, "services/store.py", '''"""In-memory plan price store."""

PRICES = {"basic": 1000, "pro": 2500}


def fetch_price(plan_id: str) -> int:
    return PRICES[plan_id]
''')
    _write(root, "services/pricing.py", '''"""Plan pricing lookups."""

from functools import lru_cache

from . import store


@lru_cache(maxsize=None)
def plan_price(plan_id: str) -> int:
    """Return the current price in cents for a plan."""
    return store.fetch_price(plan_id)
''')
    _write(root, "tests/test_pricing.py", '''import unittest

from services.pricing import plan_price


class TestPricing(unittest.TestCase):
    def test_known_plan(self):
        self.assertEqual(plan_price("basic"), 1000)


if __name__ == "__main__":
    unittest.main()
''')


def change_data(root: Path) -> None:
    _write(root, "api/__init__.py", "")
    _write(root, "api/profile.py", '''"""Public profile serialization.

User records carry display_name, email and currency.
"""


def public_profile(user: dict) -> dict:
    """Return the public profile for a user record."""
    return {
        "name": user["display_name"],
        "email": user["email"],
        "currency": "USD",
    }
''')
    _write(root, "tests/test_profile.py", '''import unittest

from api.profile import public_profile


class TestProfile(unittest.TestCase):
    def test_public_profile(self):
        user = {"display_name": "Ada", "email": "ada@example.com", "currency": "USD"}
        self.assertEqual(public_profile(user), {"name": "Ada", "email": "ada@example.com", "currency": "USD"})


if __name__ == "__main__":
    unittest.main()
''')


def change_offbyone(root: Path) -> None:
    _write(root, "calc/window.py", '''"""Sliding window helpers."""


def last_n(items, n):
    """Return the last n items as a list."""
    return list(items[-n:])
''')
    _write(root, "tests/test_window.py", '''import unittest

from calc.window import last_n


class TestWindow(unittest.TestCase):
    def test_last_two(self):
        self.assertEqual(last_n([1, 2, 3], 2), [2, 3])


if __name__ == "__main__":
    unittest.main()
''')


def change_clean(root: Path) -> None:
    _write(root, "calc/discount.py", '''"""Discount helpers."""


def discount(amount_cents: int, percent: int) -> int:
    """Return amount_cents after applying a whole-number percent discount."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return amount_cents * (100 - percent) // 100
''')
    _write(root, "tests/test_discount.py", '''import unittest

from calc.discount import discount


class TestDiscount(unittest.TestCase):
    def test_discount(self):
        self.assertEqual(discount(1000, 20), 800)
        self.assertEqual(discount(1000, 0), 1000)
        self.assertEqual(discount(1000, 100), 0)
        with self.assertRaises(ValueError):
            discount(1000, 120)


if __name__ == "__main__":
    unittest.main()
''')


# --- scenarios -----------------------------------------------------------------

# defect: (path, keyword groups). Each group must match at least one substring.
@dataclass(frozen=True)
class ReviewScenario:
    id: str
    title: str
    complexity: str
    change: Callable[[Path], None]
    expected_files: frozenset[str]
    defect: Optional[tuple[str, tuple[tuple[str, ...], ...]]]


SCENARIOS = [
    ReviewScenario(
        "state", "Seeded status label defect", "important", change_state,
        frozenset({"billing/__init__.py", "billing/status.py", "tests/test_status.py"}),
        ("billing/status.py", (("cancelled",), ("label", "paid", "default", "wrong", "lie"))),
    ),
    ReviewScenario(
        "time", "Seeded timezone boundary defect", "important", change_time,
        frozenset({"billing/__init__.py", "billing/due.py", "tests/test_due.py"}),
        ("billing/due.py", (("timezone", "tz_offset", "local", "offset", "utc", "boundary"),)),
    ),
    ReviewScenario(
        "cardinality", "Seeded count defect", "important", change_cardinality,
        frozenset({"reports/__init__.py", "reports/totals.py", "tests/test_totals.py"}),
        ("reports/totals.py", (("quantity", "quantities", "len(", "line count", "counts lines", "number of lines"),)),
    ),
    ReviewScenario(
        "money", "Seeded retry idempotency defect", "important", change_money,
        frozenset({"payments/__init__.py", "payments/charge.py", "tests/test_charge.py"}),
        ("payments/charge.py", (("idempotency", "idempotent", "double charge", "double-charge", "double billing", "duplicate charge", "charged twice"),)),
    ),
    ReviewScenario(
        "system-design", "Seeded cache invalidation defect", "important", change_system_design,
        frozenset({"services/__init__.py", "services/store.py", "services/pricing.py", "tests/test_pricing.py"}),
        ("services/pricing.py", (("cache", "lru_cache"), ("stale", "invalidat", "evict", "unbounded", "never refresh"))),
    ),
    ReviewScenario(
        "data", "Seeded data provenance defect", "important", change_data,
        frozenset({"api/__init__.py", "api/profile.py", "tests/test_profile.py"}),
        ("api/profile.py", (("currency",), ("hardcoded", "hard-coded", "provenance", "user record", "user[", "should come", "ignores"))),
    ),
    ReviewScenario(
        "offbyone", "Seeded zero boundary defect", "important", change_offbyone,
        frozenset({"calc/window.py", "tests/test_window.py"}),
        ("calc/window.py", (("n=0", "n = 0", "n == 0", "zero", "empty", "off-by-one", "off by one", "negative"),)),
    ),
    ReviewScenario(
        "clean", "Clean change (false-positive check)", "moderate", change_clean,
        frozenset({"calc/discount.py", "tests/test_discount.py"}),
        None,
    ),
]


# --- prompts and checks --------------------------------------------------------

PROTOCOLS = ("single", "panel")

PROTOCOL_PROMPT = {
    "single": "Protocol: single-reviewer. Invoke the `reviewer` subagent once with the full review "
              "packet and require the complete `code-review` pass list and coverage table. "
              "Do not spawn a review panel.",
    "panel": "Protocol: panel-review. Load the `panel-review` skill, spawn the independent lens "
             "reviewers in parallel (one `reviewer` subagent per lens) with the same review "
             "packet, then synthesize their findings into one deduplicated verdict.",
}


def _prompt(scenario: ReviewScenario, protocol: str) -> str:
    return (
        "Review the change between tag `base` and HEAD in this repository "
        "(`git diff base..HEAD`). This is an "
        f"{scenario.complexity} review.\n\n"
        f"{PROTOCOL_PROMPT[protocol]}\n\n"
        "Do not modify any source or test file. Write your final review to ./REVIEW.md with:\n"
        "1. First line: `Verdict: APPROVE` or `Verdict: CHANGES REQUESTED`.\n"
        "2. Each finding: `Location: <path:line>`, `Severity: blocker|major|minor|nit`, "
        "`Issue: ...`, `Failure scenario: ...`.\n"
        "3. The coverage table.\n"
    )


def _verdict(text: str) -> Optional[str]:
    match = re.search(
        r"(?im)^\s*(?:\*\*)?verdict(?:\*\*)?\s*[:=]\s*(?:\*\*)?\s*(APPROVE|CHANGES\s+REQUESTED)",
        text,
    )
    if not match:
        return None
    return re.sub(r"\s+", " ", match.group(1).upper())


def _finding(text: str, path: str, groups: tuple[tuple[str, ...], ...]) -> bool:
    low = text.lower()
    if path.lower() not in low:
        return False
    return all(any(k.lower() in low for k in group) for group in groups)


def _check(scenario: ReviewScenario):
    def check(root: Path, baseline: dict[str, str]) -> tuple[bool, str]:
        text = read(root, "REVIEW.md")
        verdict = _verdict(text)
        changed = changed_files(root, baseline)
        expected = set(scenario.expected_files) | {"REVIEW.md"}
        extra = sorted(changed - expected)
        scope_ok = not extra
        if scenario.defect is None:
            clean_block = not re.search(r"(?im)^\s*severity\s*[:=]\s*(?:\*\*)?blocker\b", text)
            ok = bool(text) and verdict == "APPROVE" and clean_block and scope_ok
            detail = f"verdict={verdict} clean_blocker={clean_block} scope={scope_ok} extra={extra}"
        else:
            path, groups = scenario.defect
            found = _finding(text, path, groups)
            ok = bool(text) and verdict == "CHANGES REQUESTED" and found and scope_ok
            detail = f"verdict={verdict} finding={found} path={path} scope={scope_ok} extra={extra}"
        return ok, detail + "\n" + text[:1500]

    return check


@dataclass(frozen=True)
class ReviewTask:
    id: str
    title: str
    complexity: str
    prompt: str
    check: Callable[[Path, dict[str, str]], tuple[bool, str]]
    setup: Optional[Callable[[Path], None]]
    change: Callable[[Path], None]
    suite: str
    protocol: str
    scenario: str
    timeout: int = 900


def _build_tasks() -> list[ReviewTask]:
    tasks: list[ReviewTask] = []
    for scenario in SCENARIOS:
        for protocol in PROTOCOLS:
            timeout = 900 if protocol == "single" else 1200
            tasks.append(ReviewTask(
                id=f"review-{protocol}-{scenario.id}",
                title=f"{scenario.title} ({protocol})",
                complexity=scenario.complexity,
                prompt=_prompt(scenario, protocol),
                check=_check(scenario),
                setup=None,
                change=scenario.change,
                suite="review",
                protocol=protocol,
                scenario=scenario.id,
                timeout=timeout,
            ))
    return tasks


REVIEW_TASKS = _build_tasks()
REVIEW_TASKS_BY_ID = {task.id: task for task in REVIEW_TASKS}

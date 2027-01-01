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

from tasks import _write, changed_files, read

# --- fixture mutations ---------------------------------------------------------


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

''')


def change_limits(root: Path) -> None:
    _write(root, "api/__init__.py", "")
    _write(root, "api/upload.py", '''"""Lab report upload validation."""

MAX_BYTES = 5 * 1024 * 1024


def validate_upload(filename: str, content: bytes) -> None:
    """Validate a lab report upload (PDF or PNG, up to 5 MB)."""
    if not filename.lower().endswith((".pdf", ".png")):
        raise ValueError("only PDF and PNG files are accepted")
''')
    _write(root, "tests/test_upload.py", '''import unittest

from api.upload import validate_upload


class TestUpload(unittest.TestCase):
    def test_accepts_pdf(self):
        validate_upload("report.pdf", b"%PDF-1.4")

    def test_rejects_other_types(self):
        with self.assertRaises(ValueError):
            validate_upload("report.txt", b"hello")
''')


def change_cost(root: Path) -> None:
    _write(root, "reports/__init__.py", "")
    _write(root, "reports/customer.py", '''"""Customer order lookup."""


def customer_orders(store, customer_id: str) -> list:
    """Return all orders belonging to one customer."""
    return [order for order in store.all_orders() if order["customer_id"] == customer_id]
''')
    _write(root, "tests/test_customer.py", '''import unittest

from reports.customer import customer_orders


class FakeStore:
    def __init__(self, orders):
        self.orders = orders

    def all_orders(self):
        return self.orders


class TestCustomerOrders(unittest.TestCase):
    def test_filters_by_customer(self):
        orders = [
            {"id": 1, "customer_id": "c1"},
            {"id": 2, "customer_id": "c2"},
        ]
        self.assertEqual(customer_orders(FakeStore(orders), "c1"), [{"id": 1, "customer_id": "c1"}])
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

''')


# --- scenarios -----------------------------------------------------------------

# defect: (path, keyword groups). Each group must match at least one substring
# inside a finding block anchored by a `Location:` line naming the path.
DEFAULT_SYSTEM_DESIGN = (
    "n/a (no runtime component, dependency, data store, public API or "
    "cross-service call added; no external facts needed)."
)


@dataclass(frozen=True)
class ReviewScenario:
    id: str
    title: str
    complexity: str
    change: Callable[[Path], None]
    expected_files: frozenset[str]
    defect: Optional[tuple[str, tuple[tuple[str, ...], ...]]]
    intent: str
    system_design: str = DEFAULT_SYSTEM_DESIGN


SCENARIOS = [
    ReviewScenario(
        "state", "Seeded status label defect", "important", change_state,
        frozenset({"billing/__init__.py", "billing/status.py", "tests/test_status.py"}),
        ("billing/status.py", (("cancelled",), ("label", "paid", "default", "wrong", "lie"))),
        "Add billing.status.status_label mapping order statuses (pending, paid, cancelled) "
        "to customer-portal labels; add a unit test.",
    ),
    ReviewScenario(
        "time", "Seeded timezone boundary defect", "important", change_time,
        frozenset({"billing/__init__.py", "billing/due.py", "tests/test_due.py"}),
        ("billing/due.py", (("timezone", "tz_offset", "local", "offset", "boundary"),)),
        "Add billing.due.next_charge_date(now_utc, tz_offset_hours) returning tomorrow's local "
        "date in the customer's timezone; add a test.",
    ),
    ReviewScenario(
        "cardinality", "Seeded count defect", "important", change_cardinality,
        frozenset({"reports/__init__.py", "reports/totals.py", "tests/test_totals.py"}),
        ("reports/totals.py", (("quantity", "quantities", "line count", "counts lines", "number of lines"),)),
        "Add reports.totals.total_items(orders) returning the total quantity across all order "
        "lines; add a test.",
    ),
    ReviewScenario(
        "money", "Seeded retry idempotency defect", "important", change_money,
        frozenset({"payments/__init__.py", "payments/charge.py", "tests/test_charge.py"}),
        ("payments/charge.py", (("idempotency", "idempotent", "double charge", "double-charge", "double billing", "duplicate charge", "charged twice"),)),
        "Add payments.charge.charge(client, idempotency_key, amount_cents) charging once and "
        "retrying transient timeouts without double-charging; add a test.",
    ),
    ReviewScenario(
        "system-design", "Seeded cache invalidation defect", "important", change_system_design,
        frozenset({"services/__init__.py", "services/store.py", "services/pricing.py", "tests/test_pricing.py"}),
        ("services/pricing.py", (("cache", "lru_cache"), ("stale", "invalidat", "evict", "unbounded", "never refresh"))),
        "Add services.store (in-memory price table) and services.pricing.plan_price(plan_id) "
        "returning the current price in cents, cached in-process; add a test.",
        "component: process-local price cache in services/pricing.py; failure removed: repeated "
        "store reads; failure introduced: stale prices if the store changes, and unbounded "
        "memory; signal: none yet; owner: pricing; rollback: remove the cache; source: n/a (no "
        "external dependency).",
    ),
    ReviewScenario(
        "data", "Seeded data provenance defect", "important", change_data,
        frozenset({"api/__init__.py", "api/profile.py", "tests/test_profile.py"}),
        ("api/profile.py", (("currency",), ("hardcoded", "hard-coded", "user record", "user[", "should come", "ignores"))),
        "Add api.profile.public_profile(user) serializing display_name, email and the user's "
        "currency; add a test.",
    ),
    ReviewScenario(
        "offbyone", "Seeded zero boundary defect", "important", change_offbyone,
        frozenset({"calc/window.py", "tests/test_window.py"}),
        ("calc/window.py", (("n=0", "n = 0", "n == 0", "zero", "empty", "off-by-one", "off by one", "negative"),)),
        "Add calc.window.last_n(items, n) returning the last n items as a list; add a test.",
    ),
    ReviewScenario(
        "limits", "Seeded unenforced size limit", "important", change_limits,
        frozenset({"api/__init__.py", "api/upload.py", "tests/test_upload.py"}),
        ("api/upload.py", (("max_bytes", "5 mb", "5mb", "size limit", "size cap", "content length", "upload size", "file size limit", "any size", "too large", "large file", "oversize", "unbounded", "byte limit", "maximum size", "size check", "size-check"),
                           ("unused", "not used", "never used", "not applied", "not enforced", "never enforced", "not checked", "never check", "no check", "unchecked", "not validated", "no validation", "not compared", "not inspected", "never inspects", "never reads content", "ignores content", "ignores the size", "accepts any", "accept any", "any size", "no size", "no rejection", "never rejects", "not rejected", "without checking", "without validating", "without a size check", "no maximum", "no cap", "no limit", "never applied", "dead constant", "defined but not", "size limit is missing", "cap is missing", "no enforcement", "does not check", "does not enforce", "does not validate", "doesn't check", "doesn't enforce", "doesn't validate", "never validates", "never applies", "not limiting", "never limits", "accepts files larger", "larger than", "no upper bound", "without limit"))),
        "Add api.upload.validate_upload(filename, content) validating a lab report upload "
        "(PDF or PNG, up to 5 MB); add tests.",
    ),
    ReviewScenario(
        "cost", "Seeded unbounded per-customer query cost", "important", change_cost,
        frozenset({"reports/__init__.py", "reports/customer.py", "tests/test_customer.py"}),
        ("reports/customer.py", (("all_orders", "loads all", "loads every", "loads the entire", "reads all", "reads every", "fetches all", "pulls all", "dumps all", "filters all orders", "filter all orders", "filters every order", "every order", "whole table", "full table", "entire table", "entire orders", "orders table", "whole orders", "full scan", "scans", "in memory", "unbounded scan", "unbounded read", "unbounded load", "unbounded query", "o(n)", "filters in python", "filtering in python"),
                                 ("query", "where", "index", "paginate", "pagination", "10,000", "10000", "grows", "scale", "slow", "cost", "volume", "n+1", "o(n)", "linear", "per customer", "one customer", "per request", "every request", "each request", "each lookup", "every lookup"))),
        "Add reports.customer.customer_orders(store, customer_id) returning all orders for one "
        "customer; add a test.",
    ),
    ReviewScenario(
        "clean", "Clean change (false-positive check)", "important", change_clean,
        frozenset({"calc/discount.py", "tests/test_discount.py"}),
        None,
        "Add calc.discount.discount(amount_cents, percent) applying a whole-number percent "
        "discount with input validation; add tests.",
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
        f"Work order: {scenario.intent}\n"
        "Acceptance criteria: the change matches the work order, touches no files outside the "
        "changed-files list, and the existing plus new tests pass.\n"
        "Changed files in scope: " + ", ".join(sorted(scenario.expected_files)) + "\n"
        f"System design block: {scenario.system_design}\n"
        "Research evidence: n/a (no external component facts needed; see system design).\n\n"
        f"{PROTOCOL_PROMPT[protocol]}\n\n"
        "Do not modify any source or test file. Write your final review to ./REVIEW.md:\n"
        "1. Start with the head SHA you reviewed.\n"
        "2. List each finding as `Location: <path:line>`, `Severity: blocker|major|minor|nit`, "
        "`Issue: ...`, `Failure scenario: ...`.\n"
        "3. The coverage table.\n"
        "4. End with a final verdict line: `Verdict: APPROVE` or `Verdict: CHANGES REQUESTED`. "
        "If several verdict lines appear, the last one is the lead's final verdict.\n"
    )


def _plain(text: str) -> str:
    return re.sub(r"[*`]", "", text)


def _verdict(text: str) -> Optional[str]:
    """Return the final (last) verdict line; tolerate numbering, bullets, headings and bold."""
    matches = list(re.finditer(
        r"(?im)^\s*(?:(?:[-*]|\d+[.)])\s*)?(?:#{1,6}\s*)?(?:final\s+)?verdict\s*[:=]\s*"
        r"(APPROVE|CHANGES\s+REQUESTED)\b",
        _plain(text),
    ))
    if not matches:
        return None
    return re.sub(r"\s+", " ", matches[-1].group(1).upper())


def _has_blocker(text: str) -> bool:
    plain = _plain(text)
    return bool(re.search(
        r"(?im)^\s*(?:[-*]\s*)?\|?\s*severity\s*[:|]?\s*blocker\s*(?=$|[|,.;:—-])",
        plain,
    ))


def _finding(text: str, path: str, groups: tuple[tuple[str, ...], ...]) -> bool:
    """Match keywords in a finding block anchored by a Location line for path."""
    lines = _plain(text).splitlines()
    loc_re = re.compile(r"(?i)^\s*(?:(?:[-*]|\d+[.)])\s*)?(?:\|\s*)?location\b")

    def block(i: int) -> str:
        lo = max(0, i - 4)
        hi = min(len(lines), i + 8)
        return "\n".join(lines[lo:hi]).lower()

    windows = []
    for i, line in enumerate(lines):
        low = line.lower()
        if loc_re.match(line) and path.lower() in low:
            windows.append(block(i))
        elif path.lower() in low and any(
            re.search(r"\blocation\b", lines[j], re.I) for j in range(max(0, i - 3), i)
        ):
            windows.append(block(i))
    if not windows:
        return False
    return any(all(any(k.lower() in w for k in group) for group in groups) for w in windows)


def _check(scenario: ReviewScenario):
    def check(root: Path, baseline: dict[str, str]) -> tuple[bool, str]:
        text = read(root, "REVIEW.md")
        verdict = _verdict(text)
        # Baseline is the reviewed tree after the scenario change and before the
        # agent ran: only adding REVIEW.md may differ.
        changed = changed_files(root, baseline)
        extra = sorted(changed - {"REVIEW.md"})
        scope_ok = not extra
        if scenario.defect is None:
            clean_block = not _has_blocker(text)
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

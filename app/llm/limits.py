"""Coordinate concurrent model attempts within one process.

Default adapters share a semaphore, a UTC daily counter and a pacing
clock. Counters reset on restart and do not enforce a deployment-wide
spending limit.
"""

from datetime import datetime
from datetime import timezone
import threading
import time

from app.core.config import settings
from app.llm.base import BudgetExceeded
from app.observability.metrics import llm_budget_remaining


class Limits:
    """Share admission state safely among provider threads.

    Reservations and pacing use different locks so a sleeping caller does
    not hold the daily counter lock. Providers manage the concurrency slots.

    Attributes:
        slots: Bounded semaphore held throughout a logical classification.
        lock: Protects daily rollover and reservation accounting.
        pacing_lock: Serializes paced attempt starts.
        last_attempt: Monotonic start time in seconds or None before pacing.
        budget: Maximum reservations per UTC day.
        used: Attempts reserved for the recorded day.
        day: UTC calendar date of the current counter.
    """

    def __init__(self, concurrency: int, daily_budget: int) -> None:
        """Initialize an empty daily counter with the full slot allowance.

        Args:
            concurrency: Maximum simultaneous classifications.
            daily_budget: Attempts permitted each day. Zero admits none.

        Raises:
            ValueError: Nonpositive concurrency or negative allowance.
        """
        if concurrency < 1 or daily_budget < 0:
            raise ValueError("Invalid LLM limits")
        self.slots = threading.BoundedSemaphore(concurrency)
        self.lock = threading.Lock()
        self.pacing_lock = threading.Lock()
        self.last_attempt: float | None = None
        self.budget = daily_budget
        self.used = 0
        self.day = datetime.now(timezone.utc).date()

    def pace(self, interval: float) -> None:
        """Space Gemini attempt starts across callers, retries and repairs.

        Args:
            interval: Minimum seconds between starts. The calling thread sleeps
                under the pacing lock until the monotonic deadline is reached.
        """
        with self.pacing_lock:
            if self.last_attempt is not None:
                remaining = self.last_attempt + interval - time.monotonic()
                while remaining > 0:
                    time.sleep(remaining)
                    remaining = self.last_attempt + interval - time.monotonic()
            self.last_attempt = time.monotonic()

    def reserve(self) -> None:
        """Charge one attempt and update the remaining-budget gauge atomically.

        The first reservation on a later UTC day resets the count. Retries
        and repairs cost separate attempts. Failed calls are not refunded.

        Raises:
            BudgetExceeded: No daily capacity remains for this attempt.
        """
        with self.lock:
            today = datetime.now(timezone.utc).date()
            if today > self.day:
                self.day, self.used = today, 0
            llm_budget_remaining.set(max(0, self.budget - self.used))
            if self.used >= self.budget:
                raise BudgetExceeded("Daily LLM request budget exhausted")
            self.used += 1
            llm_budget_remaining.set(self.budget - self.used)


GLOBAL_LIMITS = Limits(settings.LLM_CONCURRENCY, settings.LLM_DAILY_BUDGET)

llm_budget_remaining.set(settings.LLM_DAILY_BUDGET)

"""Thread-safe, process-wide limits shared by all default provider instances."""

from datetime import datetime
from datetime import timezone
import threading
import time

from app.core.config import settings
from app.llm.base import BudgetExceeded
from app.observability.metrics import llm_budget_remaining


class Limits:
    def __init__(self, concurrency: int, daily_budget: int):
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
        """Serialize Gemini attempt starts, including retries and repairs."""
        with self.pacing_lock:
            if self.last_attempt is not None:
                remaining = self.last_attempt + interval - time.monotonic()
                while remaining > 0:
                    time.sleep(remaining)
                    remaining = self.last_attempt + interval - time.monotonic()
            self.last_attempt = time.monotonic()

    def reserve(self) -> None:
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

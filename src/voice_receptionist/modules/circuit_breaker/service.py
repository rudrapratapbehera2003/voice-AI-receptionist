import asyncio, random, time
from .schemas import BreakerState, BreakerSnapshot


class CircuitOpen(RuntimeError): pass


class CircuitBreaker:
    def __init__(self, name, threshold=3, reset_after=15, timeout=12, retries=1):
        self.name = name
        self.threshold = threshold
        self.reset_after = reset_after
        self.timeout = timeout
        self.retries = retries
        self.state = BreakerState.CLOSED
        self.failures = 0
        self.opened_at = 0
        self._probe = False
        self._lock = asyncio.Lock()

    async def call(self, fn, *args, fallback=None, **kwargs):
        async with self._lock:
            if self.state == BreakerState.OPEN:
                if time.monotonic() - self.opened_at < self.reset_after:
                    if fallback: return await fallback() if asyncio.iscoroutinefunction(fallback) else fallback()
                    raise CircuitOpen(self.name)
                self.state = BreakerState.HALF_OPEN
            if self.state == BreakerState.HALF_OPEN:
                if self._probe: raise CircuitOpen(self.name)
                self._probe = True
        try:
            last = None
            for attempt in range(self.retries + 1):
                try:
                    result = await asyncio.wait_for(fn(*args, **kwargs), timeout=self.timeout)
                    async with self._lock:
                        self.failures = 0
                        self.state = BreakerState.CLOSED
                        self._probe = False
                    return result
                except Exception as exc:
                    last = exc
                    if attempt < self.retries: await asyncio.sleep(min(1.5 ** attempt + random.random() * .1, 3))
            raise last
        except Exception:
            async with self._lock:
                self.failures += 1
                self._probe = False
                if self.failures >= self.threshold or self.state == BreakerState.HALF_OPEN:
                    self.state = BreakerState.OPEN
                    self.opened_at = time.monotonic()
            if fallback: return await fallback() if asyncio.iscoroutinefunction(fallback) else fallback()
            raise

    def snapshot(self):
        return BreakerSnapshot(name=self.name, state=self.state, failures=self.failures,
                               retry_after=max(0, self.reset_after - (
                                       time.monotonic() - self.opened_at)) if self.state == BreakerState.OPEN else None)

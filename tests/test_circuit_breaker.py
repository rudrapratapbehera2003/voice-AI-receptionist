import asyncio
from voice_receptionist.modules.circuit_breaker.service import CircuitBreaker, CircuitOpen, BreakerState


def test_breaker_opens_and_recovers():
    async def run():
        breaker = CircuitBreaker("test", threshold=1, reset_after=0, retries=0)

        async def fail():
            raise RuntimeError("offline")

        try:
            await breaker.call(fail)
        except RuntimeError:
            pass
        assert breaker.state == BreakerState.OPEN

        async def ok():
            return "ok"

        assert await breaker.call(ok) == "ok"
        assert breaker.state == BreakerState.CLOSED

    asyncio.run(run())

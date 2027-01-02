import asyncio
from voice_receptionist.modules.filler.service import FillerController


def test_final_response_cancels_pending_filler():
    async def run():
        events = []
        controller = FillerController(threshold_ms=40)

        async def emit(value): events.append(value)

        await controller.start("turn", emit)
        await asyncio.sleep(.005)
        await controller.finish("turn")
        await asyncio.sleep(.06)
        assert events == []

    asyncio.run(run())

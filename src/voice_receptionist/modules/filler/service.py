import asyncio


class FillerController:
    def __init__(self, threshold_ms=650, phrase="One moment while I check that."):
        self.threshold = threshold_ms / 1000
        self.phrase = phrase
        self._tasks = {}

    async def start(self, turn_id, emit):
        previous = self._tasks.pop(turn_id, None)
        if previous and not previous.done(): previous.cancel()

        async def delayed():
            await asyncio.sleep(self.threshold)
            if self._tasks.get(turn_id) is asyncio.current_task():
                await emit({"event": "assistant.filler", "text": self.phrase})

        task = asyncio.create_task(delayed())
        self._tasks[turn_id] = task

    async def cancel(self, turn_id):
        task = self._tasks.pop(turn_id, None)
        if task and not task.done(): task.cancel()

    async def finish(self, turn_id):
        await self.cancel(turn_id)

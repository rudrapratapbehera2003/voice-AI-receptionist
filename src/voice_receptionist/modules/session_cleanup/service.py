from .schemas import CleanupResult


class SessionCleanup:
    def __init__(self, vault, form_memory, session_store=None):
        self.vault = vault
        self.form_memory = form_memory
        self.session_store = session_store

    async def purge(self, session_id):
        self.vault.purge(session_id)
        self.form_memory.purge(session_id)
        if self.session_store: await self.session_store.delete(session_id)
        return CleanupResult(session_id=session_id, purged=True)

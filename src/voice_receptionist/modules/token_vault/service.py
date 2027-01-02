import secrets, time
from threading import RLock


class TokenVault:
    """Session-bound opaque references raw rows never enter model context."""

    def __init__(self, ttl_seconds=1800):
        self.ttl = ttl_seconds
        self._items = {}
        self._lock = RLock()

    def put(self, session_id, kind, raw, display):
        ref = f"{kind}_ref_{secrets.token_urlsafe(12)}"
        with self._lock: self._items[ref] = (session_id, kind, raw, display, time.monotonic() + self.ttl)
        return ref

    def resolve(self, session_id, ref, kind=None):
        with self._lock:
            item = self._items.get(ref)
            if not item or item[0] != session_id or item[4] < time.monotonic() or (kind and item[1] != kind):
                self._items.pop(ref, None)
                raise KeyError("Reference expired or outside this session.")
            return dict(item[2])

    def display(self, session_id, ref):
        with self._lock:
            item = self._items.get(ref)
            if not item or item[0] != session_id or item[4] < time.monotonic(): raise KeyError("Reference expired.")
            return dict(item[3])

    def purge(self, session_id):
        with self._lock:
            for key in [k for k, v in self._items.items() if v[0] == session_id]: self._items.pop(key, None)
